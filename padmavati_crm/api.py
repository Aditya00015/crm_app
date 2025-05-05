import frappe
from frappe import _


@frappe.whitelist(allow_guest=True)
def get_customer():
    data = frappe.get_list("Customer", fields=["*"] )
    return data
  