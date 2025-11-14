# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

from __future__ import annotations
import frappe
from frappe.model.document import Document
import frappe
from frappe.utils import now_datetime, get_datetime_str
from datetime import timedelta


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


def send_material_refill_notifications():
    """
    Scheduled to run every minute (cron). Finds Material Refill records
    whose `to_time` falls within now..now+2minutes 
    """
    now = now_datetime()
    window_end = now + timedelta(minutes=2)

    start_str = get_datetime_str(now)
    end_str = get_datetime_str(window_end)

    # Query only active docs (docstatus = 0) and not yet notified
    refills = frappe.get_all(
        "Material Refill",
        filters=[
            ["to_time", "between", (start_str, end_str)],
        ],
        fields=["name", "owner", "to_time", "workstation", "added_qty"]
    )

    if not refills:
        return

    for r in refills:
        try:
            create_notification_for_refill(r)
        except Exception:
            frappe.log_error(frappe.get_traceback(), f"material_refill: notification failed for {r.name}")

    frappe.db.commit()


def create_notification_for_refill(refill):
    # Build message
    to_time_str = frappe.utils.format_datetime(refill.get("to_time"))
    subject = f"Material Refill Required: {refill.get('name')}"
    message = (
        f"Refill needed for <b>{refill.get('material') or refill.get('name')}</b> at "
        f"<b>{refill.get('workstation')}</b>. Expected at <b>{to_time_str}</b>. "
        "Please refill immediately."
    )

    # Create Notification Log (so it appears in desk notifications)
    nl = frappe.get_doc({
        "doctype": "Notification Log",
        "document_type": "Material Refill",
        "document_name": refill.get("name"),
        "for_user": refill.get("owner"),
        "subject": subject,
        "email_content": message 
    })
    nl.insert(ignore_permissions=True)
    frappe.db.commit()