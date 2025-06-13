# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class ReturnRequest(Document):
    def validate(self):
        if (
            self.has_value_changed("workflow_state")
            and self.workflow_state == "Approved"
        ):
            self.after_workflow_approval()

    def after_workflow_approval(self):
        # Group items by their original delivery note
        dn_map = {}
        for item in self.items:
            if item.against_delivery_note not in dn_map:
                dn_map[item.against_delivery_note] = []
            dn_map[item.against_delivery_note].append(item)

        for dn_name, items in dn_map.items():
            dn = frappe.new_doc("Delivery Note")
            dn.is_return = 1
            dn.return_against = dn_name
            dn.customer = self.customer
            dn.company = self.company
            dn.set_posting_time = 1
            dn.posting_date = self.posting_date
            dn.posting_time = self.posting_time

            skipped_items = []

            # Fetch existing DN items once
            dn_items = frappe.get_all(
                "Delivery Note Item",
                filters={"parent": dn_name},
                fields=[
                    "item_code",
                    "name",
                    "so_detail",
                    "against_sales_order",
                    "uom",
                    "stock_uom",
                    "conversion_factor",
                ],
            )

            for item in items:
                matched_dn_item = next(
                    (d for d in dn_items if d.item_code == item.item_code), None
                )

                if not matched_dn_item:
                    # Optional: collect skipped items for your own message
                    skipped_items.append(f"Row #{item.idx}: {item.item_code}")
                    continue

                dn.append(
                    "items",
                    {
                        "item_code": item.item_code,
                        "item_name": item.item_name,
                        "qty": item.qty * -1,
                        "uom": item.uom,
                        "conversion_factor": matched_dn_item.conversion_factor,
                        "stock_uom": matched_dn_item.stock_uom,
                        "rate": item.rate,
                        "amount": item.amount,
                        "sales_order": self.sales_order,
                        "against_sales_order": matched_dn_item.against_sales_order,
                        "so_detail": matched_dn_item.so_detail,
                        "dn_detail": matched_dn_item.name,  # Required for validation
                        "delivery_note": dn_name,
                    },
                )

            if dn.items:
                dn.insert()
                dn.submit()
                frappe.db.commit()

        frappe.msgprint(
            f"Return Delivery Note has been created against Return Request Approved."
        )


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
            "Delivery Note Item", {"against_sales_order": sales_order}, "parent"
        )
    else:
        frappe.throw(
            _("Invalid document ID: not found in Delivery Note or Sales Order")
        )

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

    posting_date = selected_items[0].get("posting_date")
    posting_time = selected_items[0].get("posting_time")
    delivery_note = selected_items[0].get("delivery_note")
    return_reason = selected_items[0].get("return_reason")

    # Step 4: Create Return Request
    return_request = frappe.get_doc(
        {
            "doctype": "Return Request",
            "customer": doctype_ref.customer,
            "sales_person": doctype_ref.custom_sales_person,
            "company": doctype_ref.company,
            "approver": approver_user_id,
            "sales_order": sales_order,
            "delivery_note": delivery_note,
            "posting_date": posting_date,
            "posting_time": posting_time,
            "return_reason":return_reason,
            "items": [
                {
                    "item_code": row.get("item_code"),
                    "item_name": row.get("item_name"),
                    "qty": row.get("qty"),
                    "conversion_factor": row.get("conversion_factor"),
                    "stock_uom": row.get("stock_uom"),
                    "uom": row.get("uom"),
                    "rate": row.get("rate"),
                    "amount": row.get("amount"),
                    "against_sales_order": row.get("against_sales_order"),
                    "against_delivery_note": delivery_note,
                }
                for row in selected_items
            ],
        }
    )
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
            "Delivery Note Item", {"parent": delivery_note}, "against_sales_order"
        )

    elif frappe.db.exists("Sales Order", doctype_id):
        sales_order = doctype_id
        # Get Delivery Note from Delivery Note Item linked to Sales Order
        delivery_note = frappe.db.get_value(
            "Delivery Note Item", {"against_sales_order": sales_order}, "parent"
        )

    else:
        frappe.throw(
            _("Invalid document ID: not found in Delivery Note or Sales Order")
        )

    # Check for existing Return Request
    existing_rr = frappe.db.get_value(
        "Return Request",
        {"sales_order": sales_order, "delivery_note": delivery_note},
        "name",
    )

    if existing_rr:
        return {"status": "exists", "name": existing_rr}
    else:
        return {"status": "not_found"}


@frappe.whitelist()
def get_returned_qty_map(delivery_note):
    from collections import defaultdict

    returned_qty_map = defaultdict(float)

    rr_items = frappe.db.get_all(
        "Return Request Items",
        filters={
            "parent": [
                "in",
                frappe.db.get_all(
                    "Return Request",
                    filters={"against_delivery_note": delivery_note},
                    pluck="name",
                ),
            ]
        },
        fields=["item_code", "qty"],
    )

    for item in rr_items:
        returned_qty_map[item.item_code] += item.qty

    return dict(returned_qty_map)


@frappe.whitelist()
def get_delivery_note(source_name, target_doc=None, args=None):
    from frappe.model.mapper import get_mapped_doc

    def set_delivery_note_reference(source_doc, target_doc):
        source_items = frappe.get_all(
            "Delivery Note Item",
            filters={"parent": source_doc.name},
            fields=["item_code", "so_detail", "name"],
        )
        # Set against_delivery_note in each mapped item
        for item in target_doc.items:
            matched = next(
                (
                    s
                    for s in source_items
                    if s.item_code == item.item_code and s.so_detail == item.so_detail
                ),
                None,
            )
            if matched:
                item.against_delivery_note = source_doc.name

    doc = get_mapped_doc(
        "Delivery Note",
        source_name,
        {
            "Delivery Note": {
                "doctype": "Return Request",
                "field_map": {
                    "customer": "customer",
                    "company": "company",
                },
            },
            "Delivery Note Item": {
                "doctype": "Return Request Items",
                "field_map": {
                    "item_code": "item_code",
                    "item_name": "item_name",
                    "qty": "qty",
                    "uom": "uom",
                    "rate": "rate",
                    "amount": "amount",
                    # "conversion_factor": "conversion_factor",
                    # "stock_uom": "stock_uom",
                    "against_sales_order": "against_sales_order",
                    "so_detail": "so_detail",
                },
            },
        },
        target_doc,
        postprocess=set_delivery_note_reference,
    )
    return doc



@frappe.whitelist()
def get_custom_item_details(item_code, uom=None):
    # Replace this with your logic — like looking up a custom price list or rate table
    item = frappe.get_doc("Item", item_code)
    uom = uom or item.stock_uom
    
    # Example dummy rate logic (you can replace this with your own child table logic)
    rate = frappe.db.get_value("Item Price", {
        "item_code": item_code,
        "price_list": "Standard Selling",
        "uom":uom,
    }, "price_list_rate") or 0

    return {
        "item_name": item.item_name,
        "uom": uom,
        "rate": rate,
        "qty":1
    }
