# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class MaterialRefill(Document):
	def validate(self):
		if self.from_time and self.added_qty:
			production_capacity = frappe.db.get_value(
				"Workstation", self.workstation, "custom_productioncapacity"
			)
			if production_capacity:
				to_time = frappe.utils.add_to_date(
					self.from_time,
					seconds=(self.added_qty / production_capacity) * 3600,
				)
				self.to_time = to_time
				time_in_mins = (self.added_qty / production_capacity) * 60
				self.time_in_mins = time_in_mins
