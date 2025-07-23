# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class DocumentRecord(Document):
	def validate(self):
		pass
		# if self.documents_name:
		# 	has_expiry = frappe.db.get_value("Documents", self.documents_name, "has_expiry")
		# 	if has_expiry:
		# 		if not self.issue_date or not self.expiry_date:
		# 			frappe.throw("Issue Date and Expiry Date are mandatory for documents with expiry.")

