# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import nowdate, getdate
from frappe.model.document import Document
class SalesIncentive(Document):
    def validate(self):
        self.set_achievement_percent()
        self.calculate_incentive()

    def set_achievement_percent(self):
        if self.target_amount and self.target_amount > 0:
            self.achievement = (self.achieved_amount / self.target_amount) * 100
        else:
            self.achievement = 0

    def calculate_incentive(self):
        self.incentive_amount = 0

        if not self.reference_incentive or not self.achieved_amount:
            return

        # Get incentive setup document
        setup = frappe.get_doc("Incentive Setup", self.reference_incentive)

        for row in setup.incentive_slabs:
            if row.from_ <= self.achieved_amount <= row.to:
                if row.incentive_type == "Percentage":
                    self.incentive_amount = (self.achieved_amount * row.incentive_value) / 100
                elif row.incentive_type == "Fixed":
                    self.incentive_amount = row.incentive_value
                break
        


def update_daily_achieved():
    today = nowdate()

    # ✅ Get Target Setting (Single Doctype)
    target_setting = frappe.get_single("Target Settings")
    based_on = target_setting.target_achieved_based_on or "Grand Total"

    # ✅ Map field to use in query
    field_to_use = "grand_total" if based_on == "Grand Total" else "net_total"

    incentives = frappe.get_all(
        "Sales Incentive",
        filters={"period_from": ["<=", today], "period_to": [">=", today]},
        pluck="name"
    )

    for incentive_name in incentives:
        incentive = frappe.get_doc("Sales Incentive", incentive_name)
        achieved = 0

        invoices = frappe.get_all(
            "Sales Invoice",
            filters={
                "posting_date": ["between", [incentive.period_from, incentive.period_to]],
                # "docstatus": 1
            },
            fields=["name", field_to_use]
        )

        for inv in invoices:
            inv_doc = frappe.get_doc("Sales Invoice", inv.name)
            for row in inv_doc.sales_team:
                if row.sales_person == incentive.sales_person:
                    achieved += inv.get(field_to_use) * (row.allocated_percentage / 100)

        incentive.achieved_amount = achieved
        incentive.save(ignore_permissions=True)

    frappe.db.commit()