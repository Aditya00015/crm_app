import frappe
from frappe.model.document import Document

class SurveyForm(Document):
    def before_submit(self):
        """Check mandatory rules and ensure contact exists before submission"""
        if self.survey_type:
            is_sample_type = frappe.db.get_value("Survey Type", self.survey_type, "is_sample_type")
            if is_sample_type and not self.sample_qty:
                frappe.throw("Sample Quantity is mandatory for this Survey Type before submission.")

        # ✅ Ensure Contact exists before submission
        self.create_or_update_contact()

    def after_insert(self):
        """After new Survey Form is created → create contact if needed"""
        self.create_or_update_contact()

    def on_update(self):
        """On every update (before submit) → keep contact updated"""
        if self.docstatus == 0:  # only in draft
            self.create_or_update_contact()

    def create_or_update_contact(self):
        if not self.contact_no:
            return

        # 🔍 Check if a Contact already exists with this number
        existing_contact = frappe.db.exists("Contact", {"mobile_no": self.contact_no})

        if existing_contact:
            # ✅ Update existing Contact
            contact = frappe.get_doc("Contact", existing_contact)
            
            # Update email if missing
            if self.user and not any(e.email_id == self.user for e in contact.email_ids):
                contact.append("email_ids", {
                    "email_id": self.user,
                    "is_primary": 0
                })

            # Update phone if missing
            if not any(p.phone == self.contact_no for p in contact.phone_nos):
                contact.append("phone_nos", {
                    "phone": self.contact_no,
                    "is_primary_phone": 0,
                    "is_primary_mobile_no": 0
                })

            # Ensure Survey Form link exists
            if not any(l.link_doctype == "Survey Form" and l.link_name == self.name for l in contact.links):
                contact.append("links", {
                    "link_doctype": "Survey Form",
                    "link_name": self.name
                })

            contact.save(ignore_permissions=True)

        else:
            # 🚀 Create new Contact
            contact = frappe.get_doc({
                "doctype": "Contact",
                "first_name": self.first_name or "Unknown",
                "email_ids": [
                    {"email_id": self.user, "is_primary": 1}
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

        frappe.msgprint(f"✅ Contact created/updated and linked to Survey Form {self.name}.")
