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
        target = float(self.target_amount or 0)
        achieved = float(self.achieved_amount or 0)

        if target > 0:
            self.achievement_ = (achieved / target) * 100
        else:
            self.achievement_ = 0

    def calculate_incentive(self):
        self.incentive_amount = 0

        if not self.reference_incentive:
            return

        setup = frappe.get_doc("Incentive Setup", self.reference_incentive)
        achievement_percent = float(self.achievement_ or 0)

        for i, row in enumerate(setup.incentive_slabs):
            from_val = float(row.from_ or 0)
            to_val = float(row.to or 0)

            if i == len(setup.incentive_slabs) - 1:
                if achievement_percent >= from_val:
                    self.incentive_amount = float(row.incentive_value or 0)
                break

            if from_val <= achievement_percent < to_val:
                self.incentive_amount = float(row.incentive_value or 0)
                break

@frappe.whitelist()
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
        pluck="name",
    )

    for incentive_name in incentives:
        incentive = frappe.get_doc("Sales Incentive", incentive_name)
        achieved = 0

        invoices = frappe.get_all(
            "Sales Invoice",
            filters={
                "posting_date": [
                    "between",
                    [incentive.period_from, incentive.period_to],
                ],
                # "docstatus": 1
            },
            fields=["name", field_to_use],
        )

        for inv in invoices:
            inv_doc = frappe.get_doc("Sales Invoice", inv.name)
            for row in inv_doc.sales_team:
                if row.sales_person == incentive.sales_person:
                    achieved += inv.get(field_to_use) * (row.allocated_percentage / 100)

        incentive.achieved_amount = achieved
        incentive.save(ignore_permissions=True)

    frappe.db.commit()
