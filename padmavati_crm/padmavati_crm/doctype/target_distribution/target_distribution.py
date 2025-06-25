# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from datetime import datetime
import json


class TargetDistribution(Document):
    @frappe.whitelist()
    def get_logged_in_details(self):
        if frappe.session.user == "Administrator":
            name_list = []
            name_list.append({"name": "Administrator"})
            self.sales_person = "Sales Team"
            self.designation = "Administrator"
            return name_list
        else:
            employee_record = frappe.get_list(
                "Employee", filters={"user_id": frappe.session.user}, fields=["name"]
            )
            salesPersonRecord = frappe.get_list(
                "Sales Person",
                filters={"employee": employee_record[0]["name"]},
                fields=["*"],
            )
            self.sales_person = salesPersonRecord[0].get("name")
            self.designation = salesPersonRecord[0].get("custom_employee_designation")
            return salesPersonRecord

    def validate(self):
        self.total_days = (
            datetime.strptime(self.to_date, "%Y-%m-%d")
            - datetime.strptime(self.from_date, "%Y-%m-%d")
        ).days

    def on_submit(self):
        frappe.enqueue(
            "padmavati_crm.public.py.salesPerson.allocateImmediateTarget",
            queue="long",
            timeout=600,
            record=self.name,
        )
