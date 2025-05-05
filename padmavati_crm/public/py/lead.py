import frappe
from frappe import _
from frappe.model.mapper import get_mapped_doc
from erpnext.crm.doctype.lead.lead import Lead


class CustomLead(Lead):
    def validate(self):
        all_lead_records = frappe.get_all(
            "Lead", fields=["name", "mobile_no", "company_name"]
        )
        for data in all_lead_records:
            if (
                data.mobile_no
                and self.mobile_no
                and data.mobile_no == self.mobile_no
                and data.name != self.name
            ):
                frappe.throw(
                    _("Lead Id {0} with mobile number {1} already exists").format(
                        data.name, data.mobile_no
                    )
                )
            # elif data.company_name and self.company_name and data.company_name == self.company_name and data.name != self.name:
            #     frappe.msgprint(
            #         _("Lead Id {0} with company name {1} already exists").format(
            #             data.name, data.company_name
            #         )
            #     )
        super(CustomLead, self).validate()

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
        target.custom_area = source.custom_area
        target.custom_society = source.custom_society
        target.custom_sub_society = source.custom_sub_society
        target.custom_street = source.custom_street
        target.custom_customer_group_alias = source.custom_lead_group_alias
        # target.custom_latitude = source.custom_latitude
        # target.custom_longitude = source.custom_longitude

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
