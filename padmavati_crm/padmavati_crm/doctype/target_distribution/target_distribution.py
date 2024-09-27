# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from datetime import datetime, timedelta
import datetime

class TargetDistribution(Document):
    @frappe.whitelist()
    def get_logged_in_details(self):
        if frappe.session.user == "Administrator":
            self.sales_person = "Sales Team"
            self.designation = "Administrator"
            return
        else:
            employee_record = frappe.get_list(
                "Employee", filters={"user_id": frappe.session.user}, fields=["name"]
            )
            salesPersonRecord = frappe.get_list(
                "Sales Person",
                filters={"employee": employee_record[0].get("name")},
                fields=["*"],
            )
            self.sales_person = salesPersonRecord[0].get("name")
            self.designation = salesPersonRecord[0].get("custom_employee_designation")
            return salesPersonRecord

    @frappe.whitelist()
    def get_weekend_date(self):
        from_date = datetime.datetime.strptime(self.from_date, "%Y-%m-%d")
        number_of_repeats = self.number_of_repeats
        days_to_add = number_of_repeats * 7
        seventh_date = from_date + timedelta(days=days_to_add - 1)
        return seventh_date.strftime("%Y-%m-%d")

    @frappe.whitelist()
    def get_monthend_date(self):
        from_date = datetime.datetime.strptime(self.from_date, "%Y-%m-%d")
        number_of_repeats = self.number_of_repeats
        days_to_add = number_of_repeats * 30
        month_date = from_date + timedelta(days=days_to_add)
        return month_date.strftime("%Y-%m-%d")

    @frappe.whitelist()
    def get_the_total_days_of_distribution(self):
        holidays_list = []
        if self.consider_holiday_list == 1:
            holidays_list = self.get_holidays()
        else:
            holidays_list = []
        holidays_list_str = [holiday.strftime("%Y-%m-%d") for holiday in holidays_list]
        from_date = datetime.datetime.strptime(str(self.from_date), "%Y-%m-%d")
        to_date = datetime.datetime.strptime(str(self.to_date), "%Y-%m-%d")

        total_days_list = []
        current_date = from_date

        # Iterate over the date range
        while current_date <= to_date:
            current_date_str = current_date.strftime("%Y-%m-%d")
            if current_date.weekday() == 6:
                if self.include_sundays == 1:
                    total_days_list.append(current_date_str)
            else:
                if current_date_str not in holidays_list_str:
                    total_days_list.append(current_date_str)

            current_date += timedelta(days=1)
        return total_days_list

    def before_submit(self):
        distribution_quantities = {}
        for dist_row in self.distribution_table:
            key = (dist_row.brand, dist_row.item_group)
            if key in distribution_quantities:
                distribution_quantities[key] += dist_row.quantity
            else:
                distribution_quantities[key] = dist_row.quantity
        for target_row in self.item_group:
            key = (target_row.brand, target_row.item_group)

            if key not in distribution_quantities:
                frappe.throw(
                    f"{target_row.brand}'s {target_row.item_group} isn't distributed."
                )
            else:
                total_distributed_quantity = distribution_quantities[key]
                if total_distributed_quantity < target_row.quantity:
                    frappe.throw(
                        f"Total quantity for {target_row.brand} in {target_row.item_group} ({total_distributed_quantity}) is less than the required quantity ({target_row.quantity}) in the Target Distribution Table."
                    )
                elif total_distributed_quantity > target_row.quantity:
                    frappe.throw(
                        f"Total quantity for {target_row.brand} in {target_row.item_group} ({total_distributed_quantity}) is greater than the required quantity ({target_row.quantity}) in the Target Distribution Table."
                    )

    # def on_submit(self):
    #     for data in self.distribution_table:
    #         existing_allocation = frappe.db.exists(
    #             "Sales Person Target Allocation",
    #             {
    #                 "sales_person": data.sales_person,
    #                 "from_date": self.from_date,
    #                 "to_date": self.to_date,
    #             }
    #         )

    #         if existing_allocation:
    #             sales_person_target_allocation = frappe.get_doc("Sales Person Target Allocation", existing_allocation)
    #         else:
    #             sales_person_target_allocation = frappe.new_doc("Sales Person Target Allocation")
    #             sales_person_target_allocation.sales_person = data.sales_person
    #             sales_person_target_allocation.from_date = self.from_date
    #             sales_person_target_allocation.to_date = self.to_date

    #         for items in self.item_group:
    #             exists_in_child = any(
    #                 row.item_group == items.item_group and row.uom == items.uom
    #                 for row in sales_person_target_allocation.get("item_target_table", [])
    #             )

    #             if not exists_in_child:
    #                 sales_person_target_allocation.append(
    #                     "item_target_table",
    #                     {
    #                         "item_group": items.item_group or "",
    #                         "uom": items.uom or "",
    #                         "quantity": items.quantity or 0,
    #                     }
    #                 )
    #         sales_person_target_allocation.lead_target = self.lead_target
    #         sales_person_target_allocation.include_sundays = self.include_sundays
    #         sales_person_target_allocation.consider_holiday_list = self.consider_holiday_list
    #         sales_person_target_allocation.holiday_list = self.holiday_list
    #         sales_person_target_allocation.state = self.state or ""
    #         sales_person_target_allocation.district = self.district or ""
    #         sales_person_target_allocation.area = self.area or ""
    #         if existing_allocation:
    #             sales_person_target_allocation.save()
    #         else:
    #             sales_person_target_allocation.insert()

    #     # Commit the changes
    #     frappe.db.commit()

    # def validate(self):
    #     from_date_str = self.from_date
    #     to_date_str = self.to_date

    #     # Convert from_date and to_date to datetime.date if they are strings
    #     if isinstance(from_date_str, str):
    #         from_date = datetime.datetime.strptime(from_date_str, '%Y-%m-%d').date()
    #     elif isinstance(from_date_str, datetime.date):
    #         from_date = from_date_str
    #     else:
    #         frappe.throw("Invalid from_date format.")

    #     if isinstance(to_date_str, str):
    #         to_date = datetime.datetime.strptime(to_date_str, '%Y-%m-%d').date()
    #     elif isinstance(to_date_str, datetime.date):
    #         to_date = to_date_str
    #     else:
    #         frappe.throw("Invalid to_date format.")

    #     # Assuming you need to compare these dates with dates from related documents
    #     lead_groups = set()
    #     error_messages = []

    #     # Collect unique sales_person from distribution_table
    #     for row in self.distribution_table:
    #         if row.sales_person:
    #             lead_groups.add(row.sales_person)

    #     # Validate each lead_group
    #     for lead_group in lead_groups:
    #         # Fetch related documents based on lead_group
    #         related_docs = frappe.get_all(
    #             "Sales Person Target Allocation",
    #             filters={"sales_person": lead_group},
    #             fields=["from_date", "to_date"]
    #         )

    #         for doc in related_docs:
    #             # Convert fetched dates from string to datetime.date if needed
    #             doc_from_date_str = doc["from_date"]
    #             doc_to_date_str = doc["to_date"]

    #             if isinstance(doc_from_date_str, str):
    #                 doc_from_date = datetime.datetime.strptime(doc_from_date_str, '%Y-%m-%d').date()
    #             elif isinstance(doc_from_date_str, datetime.date):
    #                 doc_from_date = doc_from_date_str
    #             else:
    #                 frappe.throw("Invalid from_date format in related documents.")

    #             if isinstance(doc_to_date_str, str):
    #                 doc_to_date = datetime.datetime.strptime(doc_to_date_str, '%Y-%m-%d').date()
    #             elif isinstance(doc_to_date_str, datetime.date):
    #                 doc_to_date = doc_to_date_str
    #             else:
    #                 frappe.throw("Invalid to_date format in related documents.")

    #             # Check for overlapping dates
    #             if not (to_date < doc_from_date or from_date > doc_to_date):
    #                 error_messages.append(f'The salesperson {lead_group} is busy from {doc_from_date} to {doc_to_date}.')

    #     # Display error messages if any
    #     if error_messages:
    #         frappe.throw('\n'.join(error_messages))
