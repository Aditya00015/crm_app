import frappe
from frappe import _
from frappe.utils import now_datetime, nowdate, getdate, now, today


def validate_sales_order(doc, method):
    if doc.custom_sales_person and (not doc.sales_team or len(doc.sales_team) == 0):
        doc.append("sales_team", {
            "sales_person": doc.custom_sales_person,
            "allocated_percentage": 100,
            "allocated_amount": doc.rounded_total,
        })

