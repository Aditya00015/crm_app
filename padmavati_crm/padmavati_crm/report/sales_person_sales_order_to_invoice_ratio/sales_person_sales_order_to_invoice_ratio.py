# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

# import frappe


def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data


def get_columns(filters):
    columns = [
        {
            "fieldname": "sales_person",
            "label": ("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 240,
        },
        {
            "fieldname": "employee_id",
            "label": ("Employee"),
            "fieldtype": "Link",
            "options": "Employee",
            "width": 200,
        },
        {
            "fieldname": "designation",
            "label": ("Designation"),
            "fieldtype": "Link",
            "options": "Designation",
            "width": 160,
        },
        {
            "fieldname": "salesOrder",
            "label": ("Sales Order"),
            "fieldtype": "Link",
            "options": "Sales Order",
            "width": 160,
        },
        {
            "fieldname": "salesOrderData",
            "label": ('Qty | Amnt (Allocated)'),
            "fieldtype": "Data",
            "width": 160,
        },
        {
            "fieldname": "salesinvoice",
            "label": ("Sales Invoice"),
            "fieldtype": "Link",
            "options": "Sales Invoice",
            "width": 160,
        },
        {
            "fieldname": "salesInvoiceData",
            "label": ('Qty | Amnt'),
            "fieldtype": "Data",
            "width": 160,
        },
    ]
    return columns


def get_data(filters):
    print("\n\n\n\n", filters)
    return []
