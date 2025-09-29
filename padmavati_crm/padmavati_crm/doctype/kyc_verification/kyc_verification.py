# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from datetime import datetime, timedelta


class KYCVerification(Document):
    def before_insert(self):
        self.status = "Requested"
        self.update_status()  # Ensure status is updated based on verifier_photo

        group_str = self.get_UserGroup()
        groups = [g.strip() for g in group_str.split(",")] if group_str else []

        if not groups:
            return

        query = """
            SELECT kyc.name, wcg.customer_group
            FROM `tabDocuments` kyc
            LEFT JOIN `tabWarehouse Customer Group` wcg ON kyc.name = wcg.parent
            WHERE kyc.docstatus < 2
            AND wcg.customer_group IN ({})
        """.format(
            ", ".join(["%s"] * len(groups))
        )

        kyc_docs = frappe.db.sql(query, tuple(groups), as_dict=True)

        self.set("document_checklist", [])
        for doc in kyc_docs:
            self.append(
                "document_checklist",
                {"document_name": doc["name"], "status": "Pending"},
            )

        self.set_verification_dates()

    def validate(self):
        self.update_status()
        self.set_verification_dates()
        self.fetch_customer_company()
        self.update_customer_contract_payment()
        self.create_contact()
    def create_contact(self):
        if not self.contact_no:
            return

        # 🔍 Check if a Contact already exists with this number (check parent + child table)
        existing_contact = frappe.db.exists("Contact", {"mobile_no": self.contact_no})
        if not existing_contact:
            existing_contact = frappe.db.sql("""
                SELECT parent
                FROM `tabContact Phone`
                WHERE phone = %(contact_no)s OR phone = %(contact_no)s
                LIMIT 1
            """, {"contact_no": self.contact_no}, as_dict=True)

        if existing_contact:
            return  # Already exists, do nothing

        # 🚀 Create new Contact with child tables
        contact = frappe.get_doc({
            "doctype": "Contact",
            "first_name": self.first_name or "Unknown",
            "email_ids": [
                {
                    "email_id": self.user,
                    "is_primary": 1
                }
            ] if self.user else [],
            "phone_nos": [
                {
                    "phone": self.contact_no,
                    "is_primary_phone": 1,
                    "is_primary_mobile_no": 1
                }
            ],
            "links": [
                {
                    "link_doctype": "Survey Form",
                    "link_name": self.name
                }
            ]
        })
        contact.insert(ignore_permissions=True)
        frappe.msgprint(f"Contact {contact.name} created successfully and linked to Survey Form {self.name}.")

    def update_customer_contract_payment(self):
        if self.status == "Verified" and self.reference_type == "Customer":
            customer = frappe.get_doc("Customer", self.reference_name)
            customer.is_contract_payment = 1
            customer.save(ignore_permissions=True)
            frappe.db.commit()

    def update_status(self):
        """Update the status based on verifier_photo."""
        if self.verifier_photo and self.status not in ["Verified"]:
            self.status = "Visit Completed"

    def fetch_customer_company(self):
        """Fetch customer company from Documents."""
        if self.reference_type == "Customer":
            customerLeadID = frappe.db.get_value(
                "Customer", {"name": self.reference_name}, "lead_name"
            )
            if customerLeadID:
                pass
                leadDetails = frappe.db.get_value(
                    "Lead", {"name": customerLeadID}, "company_name"
                )
                self.customer_company_name = leadDetails if leadDetails else None

    def set_verification_dates(self):
        """Set valid_from to current date and valid_to based on expiry days if status is Verified."""
        if self.status == "Verified":
            value = frappe.db.get_single_value(
                "Target Settings", "day_for_a_kyc_verification_expiry_days"
            )
            if value:
                try:
                    expiry_days = int(value)  # Convert to integer
                    self.valid_from = datetime.now()
                    self.valid_to = datetime.now() + timedelta(days=expiry_days)
                except ValueError:
                    frappe.throw(
                        "Invalid value for KYC verification expiry days. Please enter a valid number."
                    )

    @frappe.whitelist()
    def contact_number(self):
        if self.reference_type:
            contact_name = frappe.db.get_value(
                "Dynamic Link",
                {
                    "link_doctype": self.reference_type,
                    "link_name": self.reference_name,
                    "parenttype": "Contact",
                },
                "parent",
            )
            if contact_name:
                mobile_no = frappe.db.get_value(
                    "Contact Phone",
                    {
                        "parent": contact_name,
                        "parentfield": "phone_nos",
                        "is_primary_mobile_no": 1,
                    },
                    "phone",
                )
                if mobile_no:
                    return mobile_no
            if contact_name:
                email_ids = frappe.db.get_value(
                    "Contact Email",
                    {
                        "parent": contact_name,
                        "parentfield": "email_ids",
                        "is_primary": 1,
                    },
                    "email_id",
                )
                if email_ids:
                    return email_ids
        return None

    @frappe.whitelist()
    def get_address(self):
        if self.reference_type:
            address_name = frappe.db.get_value(
                "Dynamic Link",
                {
                    "link_doctype": self.reference_type,
                    "link_name": self.reference_name,
                    "parenttype": "Address",
                },
                "parent",
            )
            if address_name:
                address = frappe.db.get_value(
                    "Address",
                    {"name": address_name},
                    [
                        "address_line1",
                        "address_line2",
                        "city",
                        "state",
                        "pincode",
                        "country",
                    ],
                    as_dict=True,
                )
                if address:
                    return address
        return None

    @frappe.whitelist()
    def get_UserGroup(self):
        if self.reference_type:
            group_field_mapping = {
                "Customer": "customer_group",
                "Supplier": "supplier_group",
                "Sales Partner": "partner_type",
            }

            group_field = group_field_mapping.get(self.reference_type)

            if group_field:
                group = frappe.db.get_value(
                    self.reference_type, self.reference_name, group_field
                )
                return group
            else:
                frappe.throw(f"Group field not defined for {self.reference_type}")


@frappe.whitelist()
def kyc_verification_request(source_name, target_doc=None):
    def postprocess(source, target):
        target.requested_doc = "Sales Person"
        target.request_from = source.custom_sales_person
        target.reference_type = "Customer"
        target.reference_name = source.name
        target.group = source.customer_group
        target.name1 = source.customer_name
        target.industry_type = source.industry
        target.website = source.website

        contact_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": target.reference_type,
                "link_name": target.reference_name,
                "parenttype": "Contact",
            },
            "parent",
        )
        if contact_name:
            mobile_no = frappe.db.get_value(
                "Contact Phone",
                {
                    "parent": contact_name,
                    "parentfield": "phone_nos",
                    "is_primary_mobile_no": 1,
                },
                "phone",
            )
            if mobile_no:
                target.contact_no = mobile_no
        if contact_name:
            email_ids = frappe.db.get_value(
                "Contact Email",
                {"parent": contact_name, "parentfield": "email_ids", "is_primary": 1},
                "email_id",
            )
            if email_ids:
                target.email_address = email_ids

        address_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": target.reference_type,
                "link_name": target.reference_name,
                "parenttype": "Address",
            },
            "parent",
        )

        if address_name:
            address = frappe.db.get_value(
                "Address",
                {"name": address_name},
                [
                    "address_line1",
                    "address_line2",
                    "city",
                    "state",
                    "pincode",
                    "country",
                ],
                as_dict=True,
            )
            if address:
                target.address = ", ".join(
                    filter(
                        None,
                        [
                            address.get("address_line1"),
                            address.get("address_line2"),
                            address.get("city"),
                            address.get("state"),
                            address.get("pincode"),
                            address.get("country"),
                        ],
                    )
                )
            else:
                target.address = "Address not found"
        else:
            target.address = "No linked address"

    doclist = get_mapped_doc(
        "Customer",
        source_name,
        {
            "Customer": {
                "doctype": "KYC Verification",
                "field_map": {
                    "name": "reference_name",
                    "customer_group": "group",
                    "mobile_no": "mobile",
                    "email_ids": "email_address",
                },
            },
        },
        target_doc,
        postprocess,
    )
    return doclist


@frappe.whitelist()
def add_meeting_agendas(meeting_id, source_name):
    """Add only new meeting agendas from Meeting Schedule, avoiding duplicates."""
    meeting = frappe.get_doc("Meeting", meeting_id)
    meeting_schedule = frappe.get_doc("Meeting Schedule", source_name)

    existing_agendas = {agenda.meeting_agenda for agenda in meeting.actionables}

    for agenda in meeting_schedule.meeting_agendas:
        if agenda.meeting_agenda not in existing_agendas:
            meeting.append(
                "actionables",
                {"meeting_agenda": agenda.meeting_agenda, "date": agenda.date},
            )
    meeting.meeting_from = meeting_schedule.scheduled_from
    meeting.meeting_to = meeting_schedule.scheduled_to
    meeting.workflow_state = "Meeting Started"
    meeting.meeting_schedule = source_name
    meeting.meeting_agenda = meeting_schedule.meeting_schedule_agenda

    meeting.save()
    meeting.reload()


import frappe
from frappe import _


@frappe.whitelist()
def get_contract_items(doctype, txt, searchfield, start, page_len, filters):
    return frappe.db.sql(
        """
        SELECT DISTINCT ct.item, i.item_name
        FROM `tabContract Type` ct
        JOIN `tabItem` i ON ct.item = i.name
        WHERE ct.docstatus = 1
        AND (ct.item LIKE %(txt)s OR i.item_name LIKE %(txt)s)
        ORDER BY i.item_name
        LIMIT %(start)s, %(page_len)s
    """,
        {"txt": f"%{txt}%", "start": start, "page_len": page_len},
    )
