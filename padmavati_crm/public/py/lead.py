
import frappe
from frappe import _
from frappe.model.mapper import get_mapped_doc

class Lead():
	pass
	# def validate(self):

@frappe.whitelist()
def make_customer(source_name, target_doc=None):
	return _make_customer(source_name, target_doc)

def _make_customer(source_name, target_doc=None, ignore_permissions=False):
	def set_missing_values(source, target):
		if source.company_name:
			target.customer_type = "Company"
			target.customer_name = source.company_name
		else:
			target.customer_type = "Individual"
			target.customer_name = source.lead_name

		target.customer_group = frappe.db.get_default("Customer Group")
		target.custom_start_time = source.custom_start_time
		target.custom_end_time = source.custom_end_time
		target.custom_from = source.custom_from
		target.custom_to = source.custom_to
		target.custom_email = source.email_id
		target.custom_mobile = source.mobile_no
		target.custom_surname = source.last_name
		target.customer_group = source.custom_lead_group

		
	doclist = get_mapped_doc(
		"Lead",
		source_name,
		{
			"Lead": {
				"doctype": "Customer",
				"field_map": {
					"name": "lead_name",
					"company_name": "customer_name",
					"contact_no": "phone_1",
					"fax": "fax_1",
				},
				"field_no_map": ["disabled"],
			}
		},
		target_doc,
		set_missing_values,
		ignore_permissions=ignore_permissions,
	)

	return doclist