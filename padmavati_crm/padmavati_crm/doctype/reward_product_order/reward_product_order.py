# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import nowdate


class RewardProductOrder(Document):

    def on_update(self):
        """Check workflow_state and create Loyalty Point Entry"""
        if self.workflow_state != "Approved":
            return

        exists = frappe.db.exists(
            "Loyalty Point Entry",
            {"reference_doctype": self.doctype, "reference_name": self.name}
        )
        if exists:
            return

        loyalty_entry = frappe.get_doc({
            "doctype": "Loyalty Point Entry",
            "loyalty_program": self.loyalty_program,  
            "loyalty_program_tier" :self.product_id,
            "customer": self.customer_id,
            "loyalty_points": self.gift_points,
            # "expiry_date": self.expiry_date,
            "posting_date": nowdate(),
            # "company": self.company,
            "invoice_type": "Sales Invoice",
            # "reference_doctype": self.doctype,
            # "reference_name": self.name
        })
        loyalty_entry.insert(ignore_permissions=True)
        frappe.db.commit()
