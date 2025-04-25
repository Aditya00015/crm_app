# padmavati_crm/padmavati_crm/overrides/customer.py

from erpnext.selling.doctype.customer.customer import Customer as ERPNextCustomer
# padmavati_crm/overrides/custom_customer.py
import frappe
from erpnext.accounts.party import get_dashboard_info as erpnext_get_dashboard_info
from frappe.defaults import get_global_default

class CustomCustomer(ERPNextCustomer):
    def onload(self):
        super().onload()
        self.load_dashboard_info()

    def load_dashboard_info(self):
        info = erpnext_get_dashboard_info(self.doctype, self.name)

        if not info:
            company = get_global_default("company")
            currency = frappe.db.get_value("Company", company, "default_currency") or frappe.db.get_value("Currency", {"is_default": 1})
            info = [{
                "company": company,
                "billing_this_year": 0.0,
                "total_unpaid": 0.0,
                "currency": currency
            }]

        if self.doctype == "Customer":
            total_advance = frappe.db.sql("""
                SELECT SUM(amount)
                FROM `tabCash Collection`
                WHERE party_type=%s AND party=%s AND docstatus=1
            """, (self.doctype, self.name))[0][0] or 0.0

            for entry in info:
                entry["total_advance"] = total_advance

        # 4. push it into __onload so your JS sees it
        self.set_onload("dashboard_info", info)
