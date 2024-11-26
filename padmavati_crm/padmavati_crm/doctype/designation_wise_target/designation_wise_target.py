# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class DesignationWiseTarget(Document):
	# Check if there is already a Enabled Record for specified Designation
	def validate(self):
		if self.enable == 1:
			existing_record = self.get_existing_record()
			if existing_record:
				frappe.throw(f"There is already an enabled record for Designation '{self.designation}'")
		else:
			pass

	# Get the existing Enabled Record for specified Designation
	def get_existing_record(self):
		return frappe.db.get_list("Designation Wise Target", {"designation": self.designation, "enable": 1})