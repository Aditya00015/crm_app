# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from datetime import datetime,timedelta

from datetime import date

class DocumentRecord(Document):
    def validate(self):
        if self.documet_number:
            self.workflow_state = "Pending Verification"

        if self.issue_date and self.expiry_date:
            issue = self.issue_date
            expiry = self.expiry_date

            # Calculate month difference
            # month_diff = (expiry.year - issue.year) * 12 + (expiry.month - issue.month)
            # if expiry.day < issue.day:
            #     month_diff -= 1

            # self.validity_period_months = month_diff

            # Check if today is after expiry_date
            today = date.today()
            if today > expiry:
                self.workflow_state = "Expired"






