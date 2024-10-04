# # Copyright (c) 2024, Sanskar and contributors
# # For license information, please see license.txt

import frappe
from frappe.model.mapper import get_mapped_doc
from frappe.model.document import Document
from datetime import datetime, timedelta
from frappe.utils import getdate


class SalesPersonTargetAllocation(Document):
    def validate(self):
        if self.sales_person is not None and self.type == "Regular":
            #  ******************************************************************************** #
            #  **************************** Daily Lead Logic ********************************** #
            sales_person = frappe.get_doc("Sales Person", self.sales_person)
            day = int(self.total_distribution_days)
            lead_target = int(self.get("lead_target"))
            daily_lead_target = lead_target / day
            existing_lead = [
                lead
                for lead in sales_person.custom_lead
                if lead.date == self.get("from_date") and lead.to == self.to_date
            ]
            if not existing_lead:
                sales_person.append(
                    "custom_lead",
                    {
                        "date": self.get("from_date"),
                        "to": self.to_date,
                        "target": daily_lead_target,
                        "including_sundays": self.get("include_sundays"),
                        "consider_holiday_list": self.get("consider_holiday_list"),
                    },
                )

            daily_lead = self.item_target_table
            for data in daily_lead:
                existing_item_group_details = [
                    detail
                    for detail in sales_person.custom_daily_item_group_details
                    if detail.date == self.get("from_date")
                    and detail.to_date == self.to_date
                    and detail.item_group == data.get("item_group")
                ]
                item_quantity = int(data.get("quantity"))
                daily_item_target = item_quantity / day
                if not existing_item_group_details:
                    sales_person.append(
                        "custom_daily_item_group_details",
                        {
                            "brand": data.get("brand"),
                            "date": self.get("from_date"),
                            "to_date": self.to_date,
                            "target": daily_item_target,
                            "included_sundays": self.get("include_sundays"),
                            "consider_holiday_list": self.get("consider_holiday_list"),
                            "uom": data.get("uom"),
                            "item_group": data.get("item_group"),
                        },
                    )
            #  ******************************************************************************** #
            #  **************************** Weekly Lead Logic ********************************* #
            weeks_record_name = frappe.get_list(
                "Weeks Master", filters={"country": self.country}, fields=["name"]
            )
            week_record_data = frappe.get_doc(
                "Weeks Master", weeks_record_name[0]["name"]
            )
            from_date = datetime.strptime(self.from_date, "%Y-%m-%d").date()
            to_date = datetime.strptime(self.to_date, "%Y-%m-%d").date()
            total_days_distribution = self.get_the_total_days_of_distribution()
            total_days_count = len(total_days_distribution)
            lead_filtered_weeks = []
            itemGroup_filtered_weeks = []
            for index, week in enumerate(week_record_data.weeks):
                week_start = week.get("week_start")
                week_end = week.get("week_end")
                if (
                    (from_date >= week_start and from_date <= week_end)
                    or (to_date >= week_start and to_date <= week_end)
                    or (from_date <= week_start and to_date >= week_end)
                ):
                    relevant_days = [
                        date
                        for date in total_days_distribution
                        if week_start
                        <= datetime.strptime(date, "%Y-%m-%d").date()
                        <= week_end
                    ]
                    relevant_days_count = len(relevant_days)

                    lead_filtered_weeks.append(
                        {
                            "week_start": week_start.strftime("%Y-%m-%d"),
                            "week_end": week_end.strftime("%Y-%m-%d"),
                            "target": self.lead_target
                            / self.total_distribution_days
                            * relevant_days_count,
                            "daily_target": self.lead_target
                            / self.total_distribution_days,
                        }
                    )

                    for items in self.item_target_table:
                        itemGroup_filtered_weeks.append(
                            {
                                "week_start": week_start.strftime("%Y-%m-%d"),
                                "week_end": week_end.strftime("%Y-%m-%d"),
                                "brand": items.get("brand"),
                                "week_target": items.quantity
                                / self.total_distribution_days
                                * relevant_days_count,
                                "uom": items.get("uom"),
                                "item_group": items.get("item_group"),
                                "daily_target": items.quantity
                                / self.total_distribution_days,
                            }
                        )
            for weeks in lead_filtered_weeks:
                sales_person.append(
                    "custom_weekly_lead_details",
                    {
                        "week_start": weeks.get("week_start"),
                        "week_end": weeks.get("week_end"),
                        "target": weeks.get("target"),
                        "daily_target": weeks.get("daily_target"),
                    },
                )
            for weeks in itemGroup_filtered_weeks:
                sales_person.append(
                    "custom_weekly_item_details",
                    {
                        "week_start": weeks.get("week_start"),
                        "week_end": weeks.get("week_end"),
                        "target": weeks.get("week_target"),
                        "item_group": weeks.get("item_group"),
                        "brand": weeks.get("brand"),
                        "uom": weeks.get("uom"),
                        "daily_target": weeks.get("daily_target"),
                    },
                )
            sales_person.save()


        #  ********************************************************************************************************* #
        #  **************************** Will only Execute for Urgent Distribution ********************************** #
        elif self.sales_person is not None and self.type == "Urgent":
            #  ******************************************************************************** #
            #  **************************** Daily Lead Logic ********************************** #
            def str_to_date(date_str):
                return datetime.strptime(date_str, "%Y-%m-%d")

            modified_entry = frappe.get_doc("Sales Person", self.sales_person)
            sales_person_details = frappe.get_doc("Sales Person", self.sales_person)
            lead_regular_date_range = []
            lead_urgent_date_range = []
            lead_final_date_range = []
            itemGroup_regular_date_range = []
            itemGroup_urgent_date_range = []
            itemGroup_final_date_range = []
            if self.lead_target:
                for data in sales_person_details.get("custom_lead"):
                    lead_regular_date_range.append(
                        {
                            "from_date": data.get("date").strftime("%Y-%m-%d"),
                            "to_date": data.get("to").strftime("%Y-%m-%d"),
                            "target": data.get("target"),
                        }
                    )
                #  ***************************************************************************************************************************** #
                #  **************************** After fetching the child table data, clearing the child table ********************************** #
                modified_entry.custom_lead.clear()
                lead_urgent_date_range.append(
                    {
                        "from_date": self.from_date,
                        "to_date": self.to_date,
                        "target": self.lead_target / self.total_distribution_days,
                    }
                )
                lead_urgent = lead_urgent_date_range[0]
                lead_final_date_range.append(lead_urgent)

                for regular in lead_regular_date_range:
                    regular_from = str_to_date(regular["from_date"])
                    urgent_to = str_to_date(lead_urgent["to_date"])

                    if urgent_to < regular_from:
                        lead_final_date_range.append(regular)
                    else:
                        new_regular = {
                            "from_date": (urgent_to + timedelta(days=1)).strftime(
                                "%Y-%m-%d"
                            ),
                            "to_date": regular["to_date"],
                            "target": regular["target"],
                        }
                        lead_final_date_range.append(new_regular)
                #  ******************************************************************************** #
                #  **************************** Weekly Lead Logic ********************************* #
                lead_filtered_weeks = []
                fetch_sales_person_week_details = frappe.get_doc(
                    "Sales Person", self.sales_person
                )

                if fetch_sales_person_week_details.custom_weekly_lead_details:
                    for (
                        weeks
                    ) in fetch_sales_person_week_details.custom_weekly_lead_details:
                        lead_filtered_weeks.append(
                            {
                                "week_start": weeks.get("week_start"),
                                "week_end": weeks.get("week_end"),
                                "target": weeks.get("target"),
                                "daily_target": weeks.get("daily_target"),
                            }
                        )
                #  ***************************************************************************************************************************** #
                #  **************************** After fetching the child table data, clearing the child table ********************************** #
                modified_entry.custom_weekly_lead_details.clear()
                updated_weeks = []
                total_days_distribution = self.get_the_total_days_of_distribution()
                for week in lead_filtered_weeks:
                    week_start = week["week_start"]
                    week_end = week["week_end"]

                    relevant_days = [
                        date
                        for date in total_days_distribution
                        if week_start
                        <= datetime.strptime(date, "%Y-%m-%d").date()
                        <= week_end
                    ]
                    relevant_days_count = len(relevant_days)
                    week_target = (
                        (relevant_days_count / len(total_days_distribution))
                        * self.lead_target
                        if len(total_days_distribution) > 0
                        else 0
                    )
                    updated_weeks.append(
                        {
                            "week_start": week_start,
                            "week_end": week_end,
                            "target": week_target,
                            "length": relevant_days_count,
                        }
                    )
                for filtered_week in lead_filtered_weeks:
                    for updated_week in updated_weeks:
                        if (
                            filtered_week["week_start"] == updated_week["week_start"]
                            and filtered_week["week_end"] == updated_week["week_end"]
                            and updated_week["length"] > 0
                        ):

                            filtered_week["target"] = (
                                (
                                    updated_week["target"] / updated_week["length"]
                                    - filtered_week["daily_target"]
                                )
                                * updated_week["length"]
                            ) + filtered_week["target"]

                #  ************************************************************************************************* #
                #  **************************** Appending the data in child table ********************************** #
                for dates in lead_final_date_range:
                    modified_entry.append(
                        "custom_lead",
                        {
                            "date": dates.get("from_date"),
                            "to": dates.get("to_date"),
                            "target": dates.get("target"),
                            "including_sundays": self.get("include_sundays"),
                            "consider_holiday_list": self.get("consider_holiday_list"),
                        },
                    )
                for weeks in lead_filtered_weeks:
                    modified_entry.append(
                        "custom_weekly_lead_details",
                        {
                            "week_start": weeks["week_start"].strftime("%Y-%m-%d"),
                            "week_end": weeks["week_end"].strftime("%Y-%m-%d"),
                            "target": weeks["target"],
                        },
                    )
                modified_entry.save()
            #  ************************************************************************************** #
            #  **************************** Daily Item Group Logic ********************************** #
            if self.item_target_table:
                for data in sales_person_details.get("custom_daily_item_group_details"):
                    itemGroup_regular_date_range.append(
                        {
                            "from_date": data.get("date").strftime("%Y-%m-%d"),
                            "to_date": data.get("to_date").strftime("%Y-%m-%d"),
                            "target": data.get("target"),
                            "brand": data.get("brand"),
                            "item_group": data.get("item_group"),
                            "uom": data.get("uom"),
                        }
                    )
                modified_entry.custom_daily_item_group_details.clear()
                for data in self.item_target_table:
                    itemGroup_urgent_date_range.append(
                        {
                            "from_date": self.from_date,
                            "to_date": self.to_date,
                            "target": data.quantity / self.total_distribution_days,
                            "brand": data.brand,
                            "item_group": data.item_group,
                            "uom": data.uom,
                        }
                    )
                for urgent in itemGroup_urgent_date_range:
                    itemGroup_final_date_range.append(urgent)

                    for regular in itemGroup_regular_date_range:
                        if (
                            urgent["brand"] == regular["brand"]
                            and urgent["item_group"] == regular["item_group"]
                        ):
                            urgent_to = str_to_date(urgent["to_date"])
                            regular_from = str_to_date(regular["from_date"])

                            if urgent_to < regular_from:
                                itemGroup_final_date_range.append(regular)
                            else:
                                new_regular = {
                                    "from_date": (
                                        urgent_to + timedelta(days=1)
                                    ).strftime("%Y-%m-%d"),
                                    "to_date": regular["to_date"],
                                    "target": regular["target"],
                                    "brand": regular["brand"],
                                    "item_group": regular["item_group"],
                                    "uom": regular["uom"],
                                }
                                itemGroup_final_date_range.append(new_regular)
                #  ************************************************************************************** #
                #  **************************** Weekly Item Group Logic ********************************** #
                itemGroup_urgent_filtered_weeks = []
                itemGroup_urgent_target = []
                for items in self.item_target_table:
                    itemGroup_urgent_target.append(
                        {
                            "item_group": items.item_group,
                            "item_target": items.quantity
                            / self.total_distribution_days,
                        }
                    )
                fetch_sales_person_week_details = frappe.get_doc(
                    "Sales Person", self.sales_person
                )

                if fetch_sales_person_week_details.custom_weekly_item_details:
                    for (
                        weeks
                    ) in fetch_sales_person_week_details.custom_weekly_item_details:
                        itemGroup_urgent_filtered_weeks.append(
                            {
                                "week_start": weeks.get("week_start"),
                                "week_end": weeks.get("week_end"),
                                "target": weeks.get("target"),
                                "daily_target": weeks.get("daily_target"),
                                "item_group": weeks.get("item_group"),
                                "uom": weeks.get("uom"),
                                "brand": weeks.get("brand"),
                            }
                        )
                modified_entry.custom_weekly_item_details.clear()
                updated_itemGroup_weeks = []
                total_days_distribution = self.get_the_total_days_of_distribution()

                for week in itemGroup_urgent_filtered_weeks:
                    week_start = week["week_start"]
                    week_end = week["week_end"]
                    relevant_days = [
                        date
                        for date in total_days_distribution
                        if week_start
                        <= datetime.strptime(date, "%Y-%m-%d").date()
                        <= week_end
                    ]
                    relevant_days_count = len(relevant_days)
                    corresponding_item_target = None
                    for item_target in itemGroup_urgent_target:
                        if item_target["item_group"] == week["item_group"]:
                            corresponding_item_target = item_target["item_target"]
                            break
                    if corresponding_item_target is not None:
                        total_target = relevant_days_count * corresponding_item_target
                    else:
                        total_target = 0
                    updated_itemGroup_weeks.append(
                        {
                            "week_start": week_start,
                            "week_end": week_end,
                            "item_group": week.get("item_group"),
                            "uom": week.get("uom"),
                            "brand": week.get("brand"),
                            "target": total_target,
                            "length": relevant_days_count,
                        }
                    )
                for filtered_week in itemGroup_urgent_filtered_weeks:
                    for updated_week in updated_itemGroup_weeks:
                        if (
                            filtered_week["week_start"] == updated_week["week_start"]
                            and filtered_week["week_end"] == updated_week["week_end"]
                            and updated_week["length"] > 0
                            and filtered_week["item_group"]
                            == updated_week["item_group"]
                        ):

                            filtered_week["target"] = (
                                (
                                    updated_week["target"] / updated_week["length"]
                                    - filtered_week["daily_target"]
                                )
                                * updated_week["length"]
                            ) + filtered_week["target"]
                #  ************************************************************************************** #
                #  **************************** Appending Data in Child Tabke *************************** #
                for item_group_data in itemGroup_final_date_range:
                    modified_entry.append(
                        "custom_daily_item_group_details",
                        {
                            "brand": item_group_data.get("brand"),
                            "date": item_group_data.get("from_date"),
                            "to_date": item_group_data.get("to_date"),
                            "target": item_group_data.get("target"),
                            "included_sundays": self.get("include_sundays"),
                            "considered_holiday_list": self.get(
                                "considered_holiday_list"
                            ),
                            "uom": item_group_data.get("uom"),
                            "item_group": item_group_data.get("item_group"),
                        },
                    )
                for item_group_data in itemGroup_urgent_filtered_weeks:
                    modified_entry.append(
                        "custom_weekly_item_details",
                        {
                            "brand": item_group_data.get("brand"),
                            "item_group": item_group_data.get("item_group"),
                            "uom": item_group_data.get("uom"),
                            "week_start": item_group_data.get("week_start"),
                            "week_end": item_group_data.get("week_end"),
                            "target": item_group_data.get("target"),
                        },
                    )
            modified_entry.save()

    #  ******************************************************************************* #
    #  ******************************************************************************* #
    #  **************************** Helper Functions ********************************* #
    def get_holidays(self):
        holidays_list = []
        holiday_record = frappe.get_doc("Holiday List", self.holiday_list)
        for holiday in holiday_record.holidays:
            holidays_list.append(
                datetime.strptime(str(holiday.holiday_date), "%Y-%m-%d").date()
            )
        return holidays_list

    def get_the_total_days_of_distribution(self):
        holidays_list = []
        if self.consider_holiday_list == 1:
            holidays_list = self.get_holidays()
        else:
            holidays_list = []
        holidays_list_str = [holiday.strftime("%Y-%m-%d") for holiday in holidays_list]
        from_date = datetime.strptime(str(self.from_date), "%Y-%m-%d")
        to_date = datetime.strptime(str(self.to_date), "%Y-%m-%d")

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


#  ******************************************************************************** #
#  **************************** Mapped Doc Logic ********************************* #
@frappe.whitelist()
def create_mapped_doc(source_name):
    source_doc = frappe.get_doc("Sales Person Target Allocation", source_name)
    target_doc = frappe.new_doc("Target Distribution")
    target_doc = get_mapped_doc(
        "Sales Person Target Allocation",
        source_name,
        {
            "Sales Person Target Allocation": {
                "doctype": "Target Distribution",
            }
        },
        target_doc,
    )
    target_doc.distribution_duration_days = source_doc.total_distribution_days
    target_doc.distribution_durationdays = source_doc.total_distribution_days
    target_doc.target_priority = "Urgent"
    target_doc.allocation_record = source_doc.name
    if (
        source_doc.distribution_frequency == "Weekly"
        or source_doc.distribution_frequency == "Monthly"
    ) and (int(source_doc.number_of_repeats) > 1):
        target_doc.repeat_frequency = 1
    else:
        pass
    if source_doc.item_target_table:
        for item in source_doc.item_target_table:
            target_doc.append(
                "item_group",
                {
                    "brand": item.brand,
                    "item_group": item.item_group,
                    "uom": item.uom,
                    "quantity": item.quantity / source_doc.total_distribution_days,
                    "daily_target_quantity": item.quantity,
                },
            )
    else:
        pass
    if source_doc.lead_target:
        target_doc.append(
            "target",
            {
                "per_day_target": source_doc.lead_target
                / source_doc.total_distribution_days,
                "target": source_doc.lead_target,
            },
        )
    else:
        pass
    return target_doc
