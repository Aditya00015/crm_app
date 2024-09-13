# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class TargetDistribution(Document):
    def on_submit(self):
        # *****************Creating new record************************** #
        sales_person_target_allocation = frappe.new_doc("Sales Person Target Allocation")
        
        # *****************Populating the child table************************** #
        for data in self.target_details:
            sales_person_target_allocation.append(
                "item_target_table",
                {
                    "item_group": data.item_group or "",
                    "uom": data.uom or "",
                    "quantity": data.quantity or 0,
                }
            )
        
        # *****************Assign other fields************************** #
        sales_person_target_allocation.sales_person = self.sales_person
        sales_person_target_allocation.lead_target = self.lead_target
        sales_person_target_allocation.include_sundays = self.include_sundays
        sales_person_target_allocation.consider_holiday_list = self.consider_holiday_list
        sales_person_target_allocation.holiday_list = self.holiday_list
        sales_person_target_allocation.from_date = self.from_date
        sales_person_target_allocation.to_date = self.to_date
        sales_person_target_allocation.state = self.state or ""
        sales_person_target_allocation.district = self.district or ""
        sales_person_target_allocation.area = self.area or ""
        
        # *****************Inserting the document************************** #
        sales_person_target_allocation.insert()
