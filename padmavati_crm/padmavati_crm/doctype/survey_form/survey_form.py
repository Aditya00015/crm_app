# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class SurveyForm(Document):
    def before_submit(self):
        if self.survey_type:
            is_sample_type = frappe.db.get_value("Survey Type", self.survey_type, "is_sample_type")
            if is_sample_type and not self.sample_qty:
                frappe.throw("Sample Quantity is mandatory for this Survey Type before submission.")