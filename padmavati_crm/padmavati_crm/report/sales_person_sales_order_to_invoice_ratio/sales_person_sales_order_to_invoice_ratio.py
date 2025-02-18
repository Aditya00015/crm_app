import frappe


def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data


def get_columns(filters):
    return [
        {
            "fieldname": "sales_person",
            "label": "<center><b>Sales Person</b></center>",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 240,
        },
        {
            "fieldname": "employee_id",
            "label": "<center><b>Employee</b></center>",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 240,
        },
        {
            "fieldname": "designation",
            "label": "<center><b>Designation</b></center>",
            "fieldtype": "Link",
            "options": "Designation",
            "width": 240,
        },
        {
            "fieldname": "salesOrderData",
            "label": "<center><b>SO Qty | SO Amt</b></center>",
            "fieldtype": "Data",
            "width": 300,
        },
        {
            "fieldname": "salesOrderPayment",
            "label": "<center><b>Payment Received From SO</b></center>",
            "fieldtype": "Data",
            "width": 250,
        },
        {
            "fieldname": "salesInvoiceData",
            "label": "<center><b>SI Qty | SI Amt</b></center>",
            "fieldtype": "Data",
            "width": 300,
        },
        {
            "fieldname": "salesInvoicepayment",
            "label": "<center><b>Payment Received From SI</b></center>",
            "fieldtype": "Data",
            "width": 250,
        },
    ]


def get_data(filters):
    fromDate = filters.get("from_date")
    toDate = filters.get("to_date")
    salesPerson = filters.get("sales_person")
    finalData = []
    salesPersons = frappe.get_list(
        "Sales Person",
        filters={"enabled": 1, "name": salesPerson} if salesPerson else {"enabled": 1},
        fields=["name", "employee", "custom_employee_designation"],
    )
    for person in salesPersons:
        salesData = getSalesOrderData(person["name"], fromDate, toDate)
        finalData.append(
            {
                "sales_person": person["name"],
                "employee_id": person["employee"],
                "designation": person["custom_employee_designation"],
                "salesOrderData": f"<center>{salesData['totalQty']} | {salesData['totalQtyAmount']}</center>",
                "salesOrderPayment": f"<center>{salesData['salesOrderPayments']}</center>",
                "salesInvoiceData": f"<center>{salesData['salesInvoiceData']}</center>",
                "salesInvoicepayment": f"<center>{salesData['salesInvoicePayments']}</center>",
            }
        )
    return finalData


def getSalesOrderData(salesPerson, fromDate, toDate):
    totalQty = 0
    totalQtyAmount = 0
    totalPaymentReceived = 0
    salesInvoiceTotalQty = 0
    salesInvoiceTotalAmount = 0
    salesInvoicePayments = 0
    salesOrderList = frappe.get_list(
        "Sales Order",
        filters={
            "custom_sales_person": salesPerson,
            "transaction_date": ["between", [fromDate, toDate]],
        },
        fields=["name"],
    )
    for order in salesOrderList:
        salesOrder = frappe.get_doc("Sales Order", order["name"])
        totalPaymentReceived += getPaymentEntries(salesOrder.doctype, salesOrder.name)
        invoiceData = getSalesInvoiceData(salesPerson, salesOrder.name)
        salesInvoiceTotalQty += invoiceData["totalQty"]
        salesInvoiceTotalAmount += invoiceData["totalQtyAmount"]
        salesInvoicePayments += invoiceData["totalPaymentReceived"]
        for item in salesOrder.get("items", []):
            totalQty += item.get("qty", 0)
            totalQtyAmount += item.get("net_amount", 0)
    salesInvoiceData = f"{salesInvoiceTotalQty} | {salesInvoiceTotalAmount}"
    return {
        "totalQty": totalQty,
        "totalQtyAmount": totalQtyAmount,
        "salesOrderPayments": totalPaymentReceived,
        "salesInvoiceData": salesInvoiceData,
        "salesInvoicePayments": salesInvoicePayments
    }


def getSalesInvoiceData(salesPerson, salesOrderId):
    totalQty = 0
    totalQtyAmount = 0
    totalPaymentReceived = 0
    salesInvoiceList = frappe.get_list(
        "Sales Invoice", filters={"custom_sales_person": salesPerson}, fields=["name"]
    )
    for invoice in salesInvoiceList:
        salesInvoice = frappe.get_doc("Sales Invoice", invoice["name"])
        for item in salesInvoice.get("items", []):
            if item.get("sales_order") == salesOrderId:
                totalPaymentReceived += getPaymentEntries(salesInvoice.get("doctype"), salesInvoice.get("name"))
                totalQty += item.get("qty", 0)
                totalQtyAmount += item.get("net_amount", 0)
    return {"totalQty": totalQty, "totalQtyAmount": totalQtyAmount, "totalPaymentReceived" : totalPaymentReceived}


def getPaymentEntries(doctype, recordId):
    amountReceived = 0
    paymentList = frappe.get_list(
        "Payment Entry", filters={"docstatus": 1}, fields=["name"]
    )
    for entry in paymentList:
        paymentEntry = frappe.get_doc("Payment Entry", entry["name"])
        for record in paymentEntry.get("references", []):
            if (
                record.get("reference_doctype") == doctype
                and record.get("reference_name") == recordId
            ):
                amountReceived += record.get("allocated_amount", 0)
    return amountReceived
