# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import nowdate, flt


from erpnext.accounts.doctype.loyalty_program.loyalty_program import (
    get_loyalty_program_details_with_points,
)


class RewardProductOrder(Document):

    def validate(self):
        if self.workflow_state == "Unable to Process" and not self.notes:
            frappe.throw(f"Please add notes for 'Unable to Process'.")

        self.check_customer_points()

        redemption_mode = frappe.db.get_single_value(
            "Loyality Program Settings", "product_redemption_mode"
        )

        if redemption_mode == "Single":
            self.check_duplicate_redemption()

    def check_duplicate_redemption(self):
        """Prevent redeeming the same product twice in Single mode"""
        exists = frappe.db.exists(
            "Reward Product Order",
            {
                "customer_id": self.customer_id,
                "product_id": self.product_id,
                "workflow_state": "Requested",
                "name": ["!=", self.name],
            },
        )
        if exists:
            frappe.throw(
                f"Customer has already redeemed product '{self.product_id}'. "
                f"Duplicate redemption is not allowed in Single mode."
            )

    def check_customer_points(self):

        customer_points = int(self.customer_points or 0)
        gift_points = int(self.gift_points or 0)

        requested_points = frappe.db.sql(
            """
            SELECT COALESCE(SUM(gift_points), 0) 
            FROM `tabReward Product Order`
            WHERE customer_id = %s
                AND name != %s
                AND workflow_state = "Requested"
            """,
            (self.customer_id, self.name),
        )[0][0]

        available_points = customer_points - requested_points

        if available_points < gift_points:
            frappe.throw(
                f"Customer has only {available_points} points available (after {requested_points} already requested), "
                f"but {gift_points} points are required to redeem '{self.product_name}'."
            )

    def on_update(self):
        """Check workflow_state and create Loyalty Point Entry"""
        if self.workflow_state == "Reserved":
            exists = frappe.db.exists(
                "Loyalty Point Entry",
                {"reference_doctype": self.doctype, "reference_name": self.name},
            )
            if exists:
                return

            from frappe.utils import flt

            reward_message = f"Great choice! You’ve redeemed {self.gift_points} Points on {nowdate()} for your reward."

            loyalty_entry = frappe.get_doc(
                {
                    "doctype": "Loyalty Point Entry",
                    "loyalty_program": self.loyalty_program,
                    "loyalty_program_tier": self.product_name,
                    "customer": self.customer_id,
                    "custom_reward_product_order": self.name,
                    "loyalty_points": -abs(flt(self.gift_points)),  # always negative
                    "posting_date": nowdate(),
                    "expiry_date": nowdate(),
                    "company": self.company,
                    "custom_reward_message": reward_message,
                }
            )
            loyalty_entry.insert(ignore_permissions=True)
            frappe.db.commit()


@frappe.whitelist()
def get_customer_loyalty_points(customer, company=None):
    """Fetch active loyalty points for a given customer"""
    if not customer:
        return 0

    # fetch customer default loyalty program
    loyalty_program = frappe.db.get_value("Customer", customer, "loyalty_program")
    if not loyalty_program:
        return 0

    lp_details = get_loyalty_program_details_with_points(
        customer=customer,
        loyalty_program=loyalty_program,
        company=company,
    )

    return lp_details.get("loyalty_points", 0)
