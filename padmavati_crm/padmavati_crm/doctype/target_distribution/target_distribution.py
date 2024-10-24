# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from datetime import datetime, timedelta
import datetime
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
    def get_holidays(self):
        holidays_list = []
        holiday_record = frappe.get_doc("Holiday List", self.holiday_list)

        for holiday in holiday_record.holidays:
            if self.include_sundays == 1:
                if not holiday.weekly_off == 1:
                    holidays_list.append(
                        datetime.datetime.strptime(
                            str(holiday.holiday_date), "%Y-%m-%d"
                        ).date()
                    )
            else:
                holidays_list.append(
                    datetime.datetime.strptime(
                        str(holiday.holiday_date), "%Y-%m-%d"
                    ).date()
                )
        return holidays_list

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
        # if self.target_priority == "Urgent":
        #     distribution_quantities = {}
        #     for dist_row in self.distribution_table:
        #         key = (dist_row.brand, dist_row.item_group)
        #         if key in distribution_quantities:
        #             distribution_quantities[key] += dist_row.quantity
        #         else:
        #             distribution_quantities[key] = dist_row.quantity
        #     for target_row in self.item_group:
        #         key = (target_row.brand, target_row.item_group)
        #         total_distributed_quantity = distribution_quantities.get(key, 0)

        #         if total_distributed_quantity == 0:
        #             frappe.throw(
        #                 f"{target_row.brand}'s {target_row.item_group} isn't distributed to any Sales Person."
        #             )
        #         elif total_distributed_quantity < target_row.quantity:
        #             frappe.throw(
        #                 f"Total quantity for {target_row.brand} in {target_row.item_group} "
        #                 f"({total_distributed_quantity}) is less than required ({target_row.quantity})."
        #             )
        #         elif total_distributed_quantity > target_row.quantity:
        #             frappe.throw(
        #                 f"Total quantity for {target_row.brand} in {target_row.item_group} "
        #                 f"({total_distributed_quantity}) is greater than required ({target_row.quantity})."
        #             )
        #     total_distribution = sum(
        #         row.target for row in self.sales_person_lead_distribution
        #     )
        #     target_value = sum(row.target for row in self.target)

        #     if total_distribution != target_value:
        #         frappe.throw(
        #             f"Total distributed value ({total_distribution}) does not match target value ({target_value})."
        #         )
        if self.target_priority == "Regular":
            final_records = {}
            final_spta_records = []
            for item_group_data in self.distribution_table:
                sales_person = item_group_data.get("sales_person")
                item_group = item_group_data.get("item_group")
                brand = item_group_data.get("brand")
                quantity = item_group_data.get("quantity")
                uom = item_group_data.get("uom")
                designation = item_group_data.get("designation")
                if sales_person not in final_records:
                    final_records[sales_person] = {
                        "sales_person": sales_person,
                        "item_data": [],
                        "lead_data": 0,
                        "designation": designation,
                        "from_date": self.from_date,
                        "to_date": self.to_date,
                        "target_priority": self.target_priority,
                    }
                final_records[sales_person]["item_data"].append(
                    {
                        "brand": brand,
                        "item_group": item_group,
                        "quantity": quantity,
                        "uom": uom,
                    }
                )
            final_records = list(final_records.values())
            for lead_data in self.sales_person_lead_distribution:
                sales_person = lead_data.get("sales_person")
                for record in final_records:
                    if record["sales_person"] == sales_person:
                        record["lead_data"] = lead_data.get("target")
                        record["designation"] = lead_data.get("designation")
                        break
                else:
                    final_records.append(
                        {
                            "sales_person": sales_person,
                            "item_data": [],
                            "lead_data": lead_data.get("target"),
                            "designation": lead_data.get("designation"),
                        }
                    )
            for sales_persons in final_records:
                spta_records = frappe.get_list(
                    "Sales Person Target Allocation",
                    filters={"sales_person": sales_persons.get("sales_person"), "type" : sales_persons.get("target_priority")},
                    fields=["name" ,"from_date", "to_date", "sales_person"]
                )
                if len(spta_records) > 0:
                    for data in spta_records:
                        from_date = data.get("from_date")
                        if datetime.datetime.strptime(self.from_date, "%Y-%m-%d").date() >= from_date:
                            final_spta_records.append(data)
                error_messages = []
                for data in final_spta_records:
                    if data.get('sales_person'):
                        error_message = f"Sales Person {data.get('sales_person')} is already allocated a target from {data.get('from_date')} to {data.get('to_date')}"
                        error_messages.append(error_message)
                if error_messages:
                    frappe.throw("<br>".join(error_messages))


    def on_submit(self):
        final_records = {}
        for item_group_data in self.distribution_table:
            sales_person = item_group_data.sales_person
            item_group = item_group_data.item_group
            brand = item_group_data.brand
            quantity = item_group_data.quantity
            uom = item_group_data.uom
            designation = item_group_data.designation
            if sales_person not in final_records:
                final_records[sales_person] = {
                    "sales_person": sales_person,
                    "item_data": [],
                    "lead_data": 0,
                    "designation": designation,
                }
            final_records[sales_person]["item_data"].append(
                {
                    "brand": brand,
                    "item_group": item_group,
                    "quantity": quantity,
                    "uom": uom,
                }
            )
        final_records = list(final_records.values())
        for lead_data in self.sales_person_lead_distribution:
            sales_person = lead_data.sales_person
            for record in final_records:
                if record["sales_person"] == sales_person:
                    record["lead_data"] = lead_data.target
                    record["designation"] = lead_data.designation
                    break
            else:
                final_records.append(
                    {
                        "sales_person": sales_person,
                        "item_data": [],
                        "lead_data": lead_data.target,
                        "designation": lead_data.designation,
                    }
                )
        frappe.enqueue(
            method="padmavati_crm.padmavati_crm.doctype.target_distribution.target_distribution.create_sales_person_target_allocation",
            final_dict=final_records,
            state=self.state,
            from_date=self.from_date,
            to_date=self.to_date,
            include_sundays=self.include_sundays,
            consider_holiday_list=self.consider_holiday_list,
            distribution_duration_days=self.distribution_duration_days,
            distribution_frequency=self.distribution_frequency,
            priority=self.target_priority,
            repeats=self.number_of_repeats,
            holiday_list=self.holiday_list,
        )
    
@frappe.whitelist()
def create_sales_person_target_allocation(
    final_dict,
    state,
    from_date,
    to_date,
    include_sundays,
    consider_holiday_list,
    distribution_duration_days,
    distribution_frequency,
    priority,
    repeats,
    holiday_list,
):
    for records in final_dict:
        if (
            records["designation"] == "Sales Person" and priority == "Urgent"
        ) or priority == "Regular":
            status = "Allocated"
        else:
            status = "For Distribution"
        new_record_entry = frappe.get_doc(
            {
                "doctype": "Sales Person Target Allocation",
                "state": state,
                "sales_person": records["sales_person"],
                "designation": records["designation"],
                "designation": records["designation"],
                "from_date": from_date,
                "to_date": to_date,
                "include_sundays": include_sundays,
                "consider_holiday_list": consider_holiday_list,
                "lead_target": records["lead_data"],
                "status": status,
                "distribution_frequency": distribution_frequency,
                "total_distribution_days": distribution_duration_days,
                "type": priority,
                "number_of_repeats": repeats,
                "holiday_list": holiday_list,
            },
        )
        for data in records["item_data"]:
            new_record_entry.append(
                "item_target_table",
                {
                    "brand": data["brand"],
                    "item_group": data["item_group"],
                    "quantity": data["quantity"],
                    "uom": data["uom"],
                },
            )

        new_record_entry.insert()
        frappe.db.commit()


@frappe.whitelist()
def get_sales_person_details(itemGroupDetails, sales_person=None):
    return get_sales_person_data(itemGroupDetails, sales_person, "itemData")


@frappe.whitelist()
def get_lead_sales_person_details(leadDetails, sales_person=None):
    return get_sales_person_data(leadDetails, sales_person, "leadData")


@frappe.whitelist()
def get_sales_person_data(details, sales_person=None, data_type=None):
    """
    Fetch sales person data and return either item or lead details.

    :param details: JSON string representing either itemGroupDetails or leadDetails
    :param sales_person: Optional; JSON string of sales persons
    :param data_type: Must be either 'itemData' or 'leadData'
    :return: List of sales persons with their respective itemData or leadData
    """
    final_records = []
    sales_person_list = json.loads(sales_person) if sales_person else []
    details_list = json.loads(details) if details else []

    if data_type not in ["itemData", "leadData"]:
        frappe.throw(("Invalid data type. Must be 'itemData' or 'leadData'."))

    for salespersons in sales_person_list:
        salesPersonDetails = frappe.get_doc("Sales Person", salespersons)
        final_records.append(
            {
                "name": salesPersonDetails.get("name"),
                "designation": salesPersonDetails.get("custom_employee_designation"),
                data_type: details_list,
            }
        )

    return final_records

    
