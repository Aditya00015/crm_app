# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt
import frappe
from frappe.utils import getdate

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data

def get_columns():
    return [
        {"label": "KYC ID", "fieldname": "name", "fieldtype": "Link", "options": "KYC Verification", "width": 120},
        {"label": "Customer", "fieldname": "reference_name", "fieldtype": "Link", "options": "Customer", "width": 180},
        {"label": "Customer Shop Name", "fieldname": "customer_company_name", "fieldtype": "Data", "width": 180},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 160},
        {"label": "Customer Contact No", "fieldname": "customer_contact_number", "fieldtype": "Data", "width": 150},
        {"label": "Status", "fieldname": "status", "fieldtype": "Data", "width": 120},
        {"label": "Request Date", "fieldname": "creation", "fieldtype": "Date", "width": 120},
        {"label": "Customer Address", "fieldname": "address_html", "fieldtype": "HTML", "width": 200},
        {"label":"Verifier","fieldname":"verifier","fieldtype":"Date","width":120}
    ]


def get_data(filters):
    conditions = ""
    if filters.get("status"):
        conditions += " AND kyc.status = %(status)s"
    if filters.get("sales_person"):
        conditions += " AND kyc.request_from = %(sales_person)s"
    if filters.get("from_date") and filters.get("to_date"):
        conditions += " AND kyc.creation BETWEEN %(from_date)s AND %(to_date)s"

    return frappe.db.sql(f"""
        SELECT 
            kyc.name, 
            kyc.reference_name, 
            kyc.request_from, 
            kyc.status, 
            kyc.creation,
            kyc.customer_company_name,
            kyc.verifier,
            CONCAT('<div style="max-height:200px; overflow:auto;">', kyc.address, '</div>') AS address_html,
            emp.employee_name,
            (
                SELECT ct.mobile_no
                FROM `tabContact` ct
                INNER JOIN `tabDynamic Link` dl ON dl.parent = ct.name
                WHERE ct.is_primary_contact = 1
                  AND dl.link_doctype = 'Customer'
                  AND dl.link_name = kyc.reference_name
                LIMIT 1
            ) AS customer_contact_number

        FROM `tabKYC Verification` kyc
        LEFT JOIN `tabSales Person` sp ON kyc.request_from = sp.name
        LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name

        WHERE 1 = 1 {conditions}
        ORDER BY kyc.creation DESC
    """, filters, as_dict=True)

