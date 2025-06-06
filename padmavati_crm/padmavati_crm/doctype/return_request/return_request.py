# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from erpnext.stock.get_item_details import get_bin_details, get_default_bom, get_price_list_rate


class ReturnRequest(Document):
    pass

@frappe.whitelist()
def create_return_request(doctype_id, selected_items):
    selected_items = frappe.parse_json(selected_items)

    # Step 1: Detect and fetch the source document
    doctype_ref = None
    delivery_note = None
    sales_order = None

    if frappe.db.exists("Delivery Note", doctype_id):
        doctype_ref = frappe.get_doc("Delivery Note", doctype_id)
        delivery_note = doctype_ref.name
        sales_order = doctype_ref.items[0].against_sales_order

    elif frappe.db.exists("Sales Order", doctype_id):
        doctype_ref = frappe.get_doc("Sales Order", doctype_id)
        sales_order = doctype_ref.name

        delivery_note = frappe.db.get_value(
            "Delivery Note Item",
            {"against_sales_order": sales_order},
            "parent"
        )
    else:
        frappe.throw(_("Invalid document ID: not found in Delivery Note or Sales Order"))


    # Step 3: Validate sales person
    if not doctype_ref.custom_sales_person:
        frappe.throw(_("Sales Person not found in {0}").format(doctype_ref.doctype))

    parent_sales_person = frappe.db.get_value(
        "Sales Person", doctype_ref.custom_sales_person, "parent_sales_person"
    )
    if not parent_sales_person:
        frappe.throw(_("Parent Sales Person not found"))

    employee = frappe.db.get_value("Sales Person", parent_sales_person, "employee")
    if not employee:
        frappe.throw(_("Employee not found for Parent Sales Person"))

    approver_user_id = frappe.db.get_value("Employee", employee, "user_id")
    if not approver_user_id:
        frappe.throw(_("User ID not found in Employee"))

    # Step 4: Create Return Request
    return_request = frappe.get_doc({
        "doctype": "Return Request",
        "customer": doctype_ref.customer,
        "sales_person": doctype_ref.custom_sales_person,
        "company": doctype_ref.company,
        "approver": approver_user_id,
        "sales_order": sales_order,
        "delivery_note": delivery_note,
        "items": [
            {
                "item_code": row.get("item_code"),
                "item_name": row.get("item_name"),
                "qty": row.get("qty"),
                "conversion_factor": row.get("conversion_factor"),
                "stock_uom": row.get("stock_uom"),
                "uom": row.get("uom"),
                "rate": row.get("rate"),
                "amount": row.get("amount")
            }
            for row in selected_items
        ],
    })
    return_request.insert()
    frappe.db.commit()

    return return_request.name



@frappe.whitelist()
def check_or_create_return_request(doctype_id):
    delivery_note = None
    sales_order = None

    # Detect document type
    if frappe.db.exists("Delivery Note", doctype_id):
        delivery_note = doctype_id
        # Get Sales Order from Delivery Note Item
        sales_order = frappe.db.get_value(
            "Delivery Note Item",
            {"parent": delivery_note},
            "against_sales_order"
        )

    elif frappe.db.exists("Sales Order", doctype_id):
        sales_order = doctype_id
        # Get Delivery Note from Delivery Note Item linked to Sales Order
        delivery_note = frappe.db.get_value(
            "Delivery Note Item",
            {"against_sales_order": sales_order},
            "parent"
        )

    else:
        frappe.throw(_("Invalid document ID: not found in Delivery Note or Sales Order"))

    # Check for existing Return Request
    existing_rr = frappe.db.get_value(
        "Return Request",
        {
            "sales_order": sales_order,
            "delivery_note": delivery_note
        },
        "name"
    )

    if existing_rr:
        return {
            "status": "exists",
            "name": existing_rr
        }
    else:
        return {
            "status": "not_found"
        }
