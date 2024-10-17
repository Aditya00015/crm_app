# # Copyright (c) 2024, Sanskar and contributors
# # For license information, please see license.txt

import frappe
from frappe.model.mapper import get_mapped_doc
from frappe.model.document import Document
from datetime import datetime, timedelta
import calendar
from collections import defaultdict


class SalesPersonTargetAllocation(Document):
    
    def after_insert(self):
        if self.sales_person is not None and self.type == "Regular":
            frappe.enqueue(
                method="padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.update_sales_person_for_regular",
                queue="long",
                is_async=True,
                sales_person_name=self.sales_person,
                total_distribution_days=self.total_distribution_days,
                lead_target=self.lead_target,
                from_date=self.from_date,
                to_date=self.to_date,
                include_sundays=self.include_sundays,
                consider_holiday_list=self.consider_holiday_list,
                HolidayList=self.holiday_list,
                country=self.country,
                get_total_days=self.get_the_total_days_of_distribution(),
                item_target_table=self.item_target_table,
            )

        #  ********************************************************************************************************* #
        #  **************************** Will only Execute for Urgent Distribution ********************************** #
        elif self.sales_person is not None and self.type == "Urgent":
            frappe.enqueue(
                method="padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.update_sales_person_for_urgent",
                queue="long",
                is_async=True,
                sales_person_name=self.sales_person,
                lead_target=self.lead_target,
                from_date=self.from_date,
                to_date=self.to_date,
                include_sundays=self.include_sundays,
                consider_holiday_list=self.consider_holiday_list,
                HolidayList=self.holiday_list,
                total_distribution_days=self.total_distribution_days,
                get_total_days=self.get_the_total_days_of_distribution(),
                item_target_table=self.item_target_table,
            )


    #  ******************************************************************************* #
    #  ******************************************************************************* #
    #  **************************** Helper Functions ********************************* #
    def get_holidays(self):
        holidays_list = []
        holiday_record = frappe.get_doc("Holiday List", self.holiday_list)
        for holiday in holiday_record.holidays:
            if self.include_sundays == 1:
                if not holiday.weekly_off == 1:
                    holidays_list.append(
                        datetime.strptime(str(holiday.holiday_date), "%Y-%m-%d").date()
                    )
            else:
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


#  ******************************************************************************* #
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


#  *************************************************************************************** #
#  **************************** Whitelist Function for Regular Enqueue ******************* #
@frappe.whitelist()
def update_sales_person_for_regular(
    sales_person_name,
    total_distribution_days,
    lead_target,
    from_date,
    to_date,
    country,
    include_sundays,
    consider_holiday_list,
    item_target_table,
    get_total_days,
    HolidayList
):
    #  ******************************************************************************** #
    #  **************************** Daily Lead Logic ********************************** #
    sales_person = frappe.get_doc("Sales Person", sales_person_name)
    day = int(total_distribution_days)
    lead_target = int(lead_target)
    daily_lead_target = lead_target / day
    sales_person.custom_lead.clear()
    sales_person.append(
        "custom_lead",
        {
            "date": from_date,
            "to": to_date,
            "target": daily_lead_target,
            "including_sundays": include_sundays,
            "consider_holiday_list": consider_holiday_list,
            "holiday_list": HolidayList
        },
    )
    

    daily_lead = item_target_table
    sales_person.custom_daily_item_group_details.clear()
    for data in daily_lead:
        item_quantity = int(data.get("quantity"))
        daily_item_target = item_quantity / day
        sales_person.append(
            "custom_daily_item_group_details",
            {
                "brand": data.get("brand"),
                "date": from_date,
                "to_date": to_date,
                "target": daily_item_target,
                "included_sundays": include_sundays,
                "consider_holiday_list": consider_holiday_list,
                "uom": data.get("uom"),
                "item_group": data.get("item_group"),
            },
        )

    #  ******************************************************************************** #
    #  **************************** Weekly Lead Logic ********************************* #
    weeks_record_name = frappe.get_list(
        "Weeks Master", filters={"country": country}, fields=["name"]
    )
    week_record_data = frappe.get_doc("Weeks Master", weeks_record_name[0]["name"])
    from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    to_date = datetime.strptime(to_date, "%Y-%m-%d").date()
    total_days_distribution = get_total_days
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
                if week_start <= datetime.strptime(date, "%Y-%m-%d").date() <= week_end
            ]
            relevant_days_count = len(relevant_days)

            lead_filtered_weeks.append(
                {
                    "week_start": week_start.strftime("%Y-%m-%d"),
                    "week_end": week_end.strftime("%Y-%m-%d"),
                    "target": int(lead_target)
                    / int(total_distribution_days)
                    * relevant_days_count,
                    "daily_target": int(lead_target) / int(total_distribution_days),
                }
            )

            for items in item_target_table:
                itemGroup_filtered_weeks.append(
                    {
                        "week_start": week_start.strftime("%Y-%m-%d"),
                        "week_end": week_end.strftime("%Y-%m-%d"),
                        "brand": items.get("brand"),
                        "week_target": items.quantity
                        / int(total_distribution_days)
                        * relevant_days_count,
                        "uom": items.get("uom"),
                        "item_group": items.get("item_group"),
                        "daily_target": items.quantity / int(total_distribution_days),
                    }
                )
    sales_person.custom_weekly_lead_details.clear()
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
    sales_person.custom_weekly_item_details.clear()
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
    #  ******************************************************************************** #
    #  **************************** Monthly Lead Logic ********************************* #
    month_range_start = datetime.strptime(
        datetime.strftime(from_date, "%Y-%m-%d"), "%Y-%m-%d"
    ).month
    month_range_end = datetime.strptime(
        datetime.strftime(to_date, "%Y-%m-%d"), "%Y-%m-%d"
    ).month
    total_dates = get_total_days
    daily_target = lead_target / len(total_dates)
    month_days_count = defaultdict(int)
    months_in_range = [
        calendar.month_name[month]
        for month in range(month_range_start, month_range_end + 1)
    ]
    for date_str in total_dates:
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        month_name = date_obj.strftime("%B")  # Get the full month name

        if month_name in months_in_range:
            month_days_count[month_name] += 1
    month_days_list = [
        {"Month": month, "Days": count, "target": daily_target * count}
        for month, count in month_days_count.items()
    ]
    monthly_item_list = []
    for data in month_days_list:
        month_record = frappe.get_doc("Months Master", data.get("Month"))
        data["month_start"] = datetime.strftime(month_record.month_start, "%Y-%m-%d")
        data["month_end"] = datetime.strftime(month_record.month_end, "%Y-%m-%d")
        data["daily_target"] = daily_target
    for items in item_target_table:
        for data in month_days_list:
            monthly_item_list.append(
                {
                    "month_start": data.get("month_start"),
                    "month_end": data.get("month_end"),
                    "item_group": items.get("item_group"),
                    "brand": items.get("brand"),
                    "uom": items.get("uom"),
                    "target": (items.get("quantity") / len(total_days_distribution))
                    * data.get("Days"),
                    "daily_target": items.get("quantity")
                    / len(total_days_distribution),
                }
            )
    sales_person.custom_monthly_lead_details.clear()       
    for data in month_days_list:
        sales_person.append(
            "custom_monthly_lead_details",
            {
                "month_start": data.get("month_start"),
                "month_end": data.get("month_end"),
                "target": data.get("target"),
                "daily_target": data.get("daily_target"),
            },
        )
    sales_person.custom_monthly_item_details.clear()
    for data in monthly_item_list:
        sales_person.append(
            "custom_monthly_item_details",
            {
                "item_group": data.get("item_group"),
                "brand": data.get("brand"),
                "uom": data.get("uom"),
                "month_start_date": data.get("month_start"),
                "month_end_date": data.get("month_end"),
                "target": data.get("target"),
                "daily_target": data.get("daily_target"),
            },
        )
    sales_person.save()
    #  ******************************************************************************** #
    #  **************************** Quarterly Lead Logic ****************************** #
    quarter_dict = [
        {"Q1": ["April", "May", "June"]},
        {"Q2": ["July", "August", "September"]},
        {"Q3": ["October", "November", "December"]},
        {"Q4": ["January", "February", "March"]},
    ]
    month_range_start = datetime.strptime(
        datetime.strftime(from_date, "%Y-%m-%d"), "%Y-%m-%d"
    ).month
    month_range_end = datetime.strptime(
        datetime.strftime(to_date, "%Y-%m-%d"), "%Y-%m-%d"
    ).month
    total_dates = get_total_days
    daily_target = lead_target / len(total_dates)
    month_days_count = defaultdict(int)
    months_in_range = [
        calendar.month_name[month]
        for month in range(month_range_start, month_range_end + 1)
    ]
    for date_str in total_dates:
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        month_name = date_obj.strftime("%B")

        if month_name in months_in_range:
            month_days_count[month_name] += 1
    month_days_list = [
        {"Month": month, "Days": count, "target": daily_target * count}
        for month, count in month_days_count.items()
    ]
    for data in month_days_list:
        month_record = frappe.get_doc("Months Master", data.get("Month"))
        data["month_start"] = datetime.strftime(month_record.month_start, "%Y-%m-%d")
        data["month_end"] = datetime.strftime(month_record.month_end, "%Y-%m-%d")
        data["daily_target"] = daily_target
    matched_quarters = []
    quarter_months = []
    quarter_itemGroup_list = []
    for quarter in quarter_dict:
        for q, months in quarter.items():
            total_target = 0
            days_count = 0
            matching_months = []
            for month in months:
                for data in month_days_list:
                    if data["Month"] == month:
                        matching_months.append(quarter.get(q))
                        total_target += data["target"]
                        days_count += data["Days"]
            if matching_months:
                matched_quarters.append(
                    {
                        q: matching_months,
                        "target": total_target,
                        "quarter_days_count": days_count,
                    }
                )
    for quarter_data in matched_quarters:
        for q, months in quarter_data.items():
            if isinstance(months, list) and months:
                first_month = months[0][0]
                last_month = months[0][-1]
                quarter_months.append(
                    {
                        "Quarter": q,
                        "First_Month": frappe.get_doc(
                            "Months Master", first_month
                        ).month_start,
                        "Last_Month": frappe.get_doc(
                            "Months Master", last_month
                        ).month_end,
                        "Target": quarter_data.get("target"),
                        "Quarter_Days": quarter_data.get("quarter_days_count"),
                    }
                )
    for items in item_target_table:
        for data in quarter_months:
            quarter_itemGroup_list.append(
                {
                    "item_group": items.get("item_group"),
                    "uom": items.get("uom"),
                    "brand": items.get("brand"),
                    "First_Month": data.get("First_Month"),
                    "Last_Month": data.get("Last_Month"),
                    "item_quarter_target": (
                        items.get("quantity") / int(total_distribution_days)
                    )
                    * data.get("Quarter_Days"),
                }
            )
    sales_person.custom_quarterly_lead_details.clear()        
    for data in quarter_months:
        sales_person.append(
            "custom_quarterly_lead_details",
            {
                "quarter_start_date": data.get("First_Month"),
                "quarter_end_date": data.get("Last_Month"),
                "target": data.get("Target"),
            },
        )
    sales_person.custom_quarterly_item_details.clear()        
    for data in quarter_itemGroup_list:
        sales_person.append(
            "custom_quarterly_item_details",
            {
                "brand": data.get("brand"),
                "item_group": data.get("item_group"),
                "uom": data.get("uom"),
                "quarter_start_date": data.get("First_Month"),
                "quarter_end_date": data.get("Last_Month"),
                "target": data.get("item_quarter_target"),
            },
        )
    sales_person.save()


#  *************************************************************************************** #
#  **************************** Whitelist Function for Urgent Enqueue ******************** #
@frappe.whitelist()
def update_sales_person_for_urgent(
    sales_person_name,
    lead_target,
    from_date,
    to_date,
    include_sundays,
    consider_holiday_list,
    total_distribution_days,
    get_total_days,
    item_target_table,
    HolidayList
):
    #  ******************************************************************************** #
    #  **************************** Daily Lead Logic ********************************** #
    def str_to_date(date_str):
        return datetime.strptime(date_str, "%Y-%m-%d")

    modified_entry = frappe.get_doc("Sales Person", sales_person_name)
    sales_person_details = frappe.get_doc("Sales Person", sales_person_name)
    lead_regular_date_range = []
    lead_urgent_date_range = []
    lead_final_date_range = []
    itemGroup_regular_date_range = []
    itemGroup_urgent_date_range = []
    itemGroup_final_date_range = []
    if lead_target:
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
                "from_date": from_date,
                "to_date": to_date,
                "target": int(lead_target) / int(total_distribution_days),
            }
        )
        lead_urgent = lead_urgent_date_range[0]
        lead_final_date_range.append(lead_urgent)
        final_from_date = datetime.strptime(lead_final_date_range[0]['from_date'], '%Y-%m-%d')
        adjusted_to_date = (final_from_date - timedelta(days=1)).strftime('%Y-%m-%d')
        lead_regular_date_range[0]['to_date'] = adjusted_to_date
        final_output = lead_final_date_range + lead_regular_date_range
        #  ******************************************************************************** #
        #  **************************** Weekly Lead Logic ********************************* #
        lead_filtered_weeks = []
        fetch_sales_person_week_details = frappe.get_doc(
            "Sales Person", sales_person_name
        )

        if fetch_sales_person_week_details.custom_weekly_lead_details:
            for weeks in fetch_sales_person_week_details.custom_weekly_lead_details:
                lead_filtered_weeks.append(
                    {
                        "week_start": weeks.get("week_start"),
                        "week_end": weeks.get("week_end"),
                        "target": weeks.get("target"),
                        "daily_target": weeks.get("daily_target"),
                    }
                )
        #  ******************************************************************************************** #
        #  ************* After fetching the child table data, clearing the child table **************** #
        modified_entry.custom_weekly_lead_details.clear()
        updated_weeks = []
        total_days_distribution = get_total_days
        for week in lead_filtered_weeks:
            week_start = week["week_start"]
            week_end = week["week_end"]

            relevant_days = [
                date
                for date in total_days_distribution
                if week_start <= datetime.strptime(date, "%Y-%m-%d").date() <= week_end
            ]
            relevant_days_count = len(relevant_days)
            week_target = (
                (relevant_days_count / len(total_days_distribution)) * int(lead_target)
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
        #  ******************************************************************************** #
        #  **************************** Monthly Lead Logic ******************************** #
        fetch_sales_person_month_details = frappe.get_doc(
            "Sales Person", sales_person_name
        )
        if fetch_sales_person_month_details.custom_monthly_lead_details:
            lead_filtered_months = []
            for data in fetch_sales_person_month_details.custom_monthly_lead_details:
                lead_filtered_months.append(
                    {
                        "month_start": data.get("month_start"),
                        "month_end": data.get("month_end"),
                        "target": data.get("target"),
                        "daily_target": data.get("daily_target"),
                    }
                )
        #  ******************************************************************************************** #
        #  ************* After fetching the child table data, clearing the child table **************** #
        updated_months = []
        modified_entry.custom_monthly_lead_details.clear()
        total_days_distribution = get_total_days
        for month in lead_filtered_months:
            month_start = month["month_start"]
            month_end = month["month_end"]

            relevant_days = [
                date
                for date in total_days_distribution
                if month_start
                <= datetime.strptime(date, "%Y-%m-%d").date()
                <= month_end
            ]
            relevant_days_count = len(relevant_days)
            month_target = (
                (relevant_days_count / len(total_days_distribution)) * int(lead_target)
                if len(total_days_distribution) > 0
                else 0
            )
            updated_months.append(
                {
                    "month_start": month_start,
                    "month_end": month_end,
                    "target": month_target,
                    "length": relevant_days_count,
                }
            )
        for filtered_month in lead_filtered_months:
            for updated_month in updated_months:
                if (
                    filtered_month["month_start"] == updated_month["month_start"]
                    and filtered_month["month_end"] == updated_month["month_end"]
                    and updated_month["length"] > 0
                ):

                    filtered_month["target"] = (
                        (
                            updated_month["target"] / updated_month["length"]
                            - filtered_month["daily_target"]
                        )
                        * updated_month["length"]
                    ) + filtered_month["target"]
        #  ******************************************************************************** #
        #  **************************** Quarterly Lead Logic ****************************** #
        updated_months_for_quarter = []
        quarter_uregnt_lead_target = []
        fetch_sales_person_month_details_for_quarter = frappe.get_doc(
            "Sales Person", sales_person_name
        )
        if fetch_sales_person_month_details_for_quarter.custom_monthly_lead_details:
            lead_filtered_months = []
            for (
                data
            ) in (
                fetch_sales_person_month_details_for_quarter.custom_monthly_lead_details
            ):
                lead_filtered_months.append(
                    {
                        "month_start": data.get("month_start"),
                        "month_end": data.get("month_end"),
                        "target": data.get("target"),
                        "daily_target": data.get("daily_target"),
                    }
                )
            #  ******************************************************************************************** #
            #  ************* After fetching the child table data, clearing the child table **************** #
            modified_entry.custom_quarterly_lead_details.clear()
            total_days_distribution = get_total_days
            for month in lead_filtered_months:
                month_start = month["month_start"]
                month_end = month["month_end"]

                relevant_days = [
                    date
                    for date in total_days_distribution
                    if month_start
                    <= datetime.strptime(date, "%Y-%m-%d").date()
                    <= month_end
                ]
                relevant_days_count = len(relevant_days)
                month_target = (
                    (relevant_days_count / len(total_days_distribution))
                    * int(lead_target)
                    if len(total_days_distribution) > 0
                    else 0
                )
                updated_months_for_quarter.append(
                    {
                        "month_start": month_start,
                        "month_end": month_end,
                        "target": month_target,
                        "length": relevant_days_count,
                    }
                )
            for filtered_month in lead_filtered_months:
                for updated_month in updated_months_for_quarter:
                    if (
                        filtered_month["month_start"] == updated_month["month_start"]
                        and filtered_month["month_end"] == updated_month["month_end"]
                        and updated_month["length"] > 0
                    ):

                        filtered_month["target"] = (
                            (
                                updated_month["target"] / updated_month["length"]
                                - filtered_month["daily_target"]
                            )
                            * updated_month["length"]
                        ) + filtered_month["target"]
            quarter_dict = [
                {"Q1": ["April", "May", "June"]},
                {"Q2": ["July", "August", "September"]},
                {"Q3": ["October", "November", "December"]},
                {"Q4": ["January", "February", "March"]},
            ]
            grouped_quarter_dict = []
            for dates in lead_filtered_months:
                grouped_quarter_dict.append(
                    {
                        "month": calendar.month_name[
                            datetime.strptime(
                                datetime.strftime(dates.get("month_start"), "%Y-%m-%d"),
                                "%Y-%m-%d",
                            ).month
                        ],
                        "target": dates.get("target"),
                    }
                )
            matched_urgent_quarters = []
            for quarter in quarter_dict:
                for q, months in quarter.items():
                    total_target = 0
                    found_match = False
                    for month in months:
                        for data in grouped_quarter_dict:
                            if data["month"] == month:
                                total_target += data["target"]
                                found_match = True
                    if found_match:
                        matched_urgent_quarters.append(
                            {
                                q: months,
                                "target": total_target,
                            }
                        )
            final_quarter_months = []
            for quarter_data in matched_urgent_quarters:
                for q, months in quarter_data.items():
                    if isinstance(months, list) and months:
                        first_month = months[0]
                        last_month = months[-1]
                        final_quarter_months.append(
                            {
                                "Quarter": q,
                                "First_Month": frappe.get_doc(
                                    "Months Master", first_month
                                ).month_start,
                                "Last_Month": frappe.get_doc(
                                    "Months Master", last_month
                                ).month_end,
                                "Total_Target": quarter_data["target"],
                            }
                        )
        #  ************************************************************************************************* #
        #  **************************** Appending the data in child table ********************************** #
        for dates in final_output:
            modified_entry.append(
                "custom_lead",
                {
                    "date": dates.get("from_date"),
                    "to": dates.get("to_date"),
                    "target": dates.get("target"),
                    "including_sundays": include_sundays,
                    "consider_holiday_list": consider_holiday_list,
                    "holiday_list":HolidayList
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
        for months in lead_filtered_months:
            modified_entry.append(
                "custom_monthly_lead_details",
                {
                    "month_start": months["month_start"].strftime("%Y-%m-%d"),
                    "month_end": months["month_end"].strftime("%Y-%m-%d"),
                    "target": months["target"],
                },
            )
        for data in final_quarter_months:
            modified_entry.append(
                "custom_quarterly_lead_details",
                {
                    "quarter_start_date": data.get("First_Month"),
                    "quarter_end_date": data.get("Last_Month"),
                    "target": data.get("Total_Target"),
                },
            )
    modified_entry.save()
    #  ************************************************************************************** #
    #  **************************** Daily Item Group Logic ********************************** #
    if item_target_table:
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
        for data in item_target_table:
            itemGroup_urgent_date_range.append(
                {
                    "from_date": from_date,
                    "to_date": to_date,
                    "target": data.quantity / int(total_distribution_days),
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
                            "from_date": (urgent_to + timedelta(days=1)).strftime(
                                "%Y-%m-%d"
                            ),
                            "to_date": regular["to_date"],
                            "target": regular["target"],
                            "brand": regular["brand"],
                            "item_group": regular["item_group"],
                            "uom": regular["uom"],
                        }
                        itemGroup_final_date_range.append(new_regular)
        final_itemgroup_output = []
        urgent_item = itemGroup_urgent_date_range[0]
        regular_item = itemGroup_regular_date_range[0]
        if urgent_item['brand'] == regular_item['brand'] and urgent_item['item_group'] == regular_item['item_group']:
            final_itemgroup_output.append({
                'from_date': urgent_item['from_date'],
                'to_date': urgent_item['to_date'],
                'target': urgent_item['target'],  
                'brand': urgent_item['brand'],
                'item_group': urgent_item['item_group'],
                'uom': regular_item['uom']  
            })
            final_itemgroup_output.append({
                'from_date': regular_item['from_date'],
                'to_date': (datetime.strptime(urgent_item['from_date'], '%Y-%m-%d') - timedelta(days=1)).strftime('%Y-%m-%d'),
                'target': regular_item['target'], 
                'brand': regular_item['brand'],
                'item_group': regular_item['item_group'],
                'uom': regular_item['uom']  
            })
        #  ************************************************************************************** #
        #  **************************** Weekly Item Group Logic ********************************* #
        itemGroup_urgent_filtered_weeks = []
        itemGroup_urgent_target = []
        for items in item_target_table:
            itemGroup_urgent_target.append(
                {
                    "item_group": items.item_group,
                    "item_target": items.quantity / int(total_distribution_days),
                }
            )
        fetch_sales_person_week_details = frappe.get_doc(
            "Sales Person", sales_person_name
        )

        if fetch_sales_person_week_details.custom_weekly_item_details:
            for weeks in fetch_sales_person_week_details.custom_weekly_item_details:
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
        total_days_distribution = get_total_days

        for week in itemGroup_urgent_filtered_weeks:
            week_start = week["week_start"]
            week_end = week["week_end"]
            relevant_days = [
                date
                for date in total_days_distribution
                if week_start <= datetime.strptime(date, "%Y-%m-%d").date() <= week_end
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
                    and filtered_week["item_group"] == updated_week["item_group"]
                ):

                    filtered_week["target"] = (
                        (
                            updated_week["target"] / updated_week["length"]
                            - filtered_week["daily_target"]
                        )
                        * updated_week["length"]
                    ) + filtered_week["target"]
        #  ************************************************************************************** #
        #  **************************** Monthly Item Group Logic ******************************** #
        itemGroup_urgent_filtered_months = []
        itemGroup_urgent_target_months = []
        for items in item_target_table:
            itemGroup_urgent_target_months.append(
                {
                    "item_group": items.item_group,
                    "item_target": items.quantity / int(total_distribution_days),
                }
            )
        fetch_sales_person_months_details = frappe.get_doc(
            "Sales Person", sales_person_name
        )
        if fetch_sales_person_months_details.custom_monthly_item_details:
            for months in fetch_sales_person_months_details.custom_monthly_item_details:
                itemGroup_urgent_filtered_months.append(
                    {
                        "month_start": months.get("month_start_date"),
                        "month_end": months.get("month_end_date"),
                        "target": months.get("target"),
                        "daily_target": months.get("daily_target"),
                        "item_group": months.get("item_group"),
                        "uom": months.get("uom"),
                        "brand": months.get("brand"),
                    }
                )
        modified_entry.custom_monthly_item_details.clear()
        updated_itemGroup_months = []
        total_days_distribution = get_total_days
        for month in itemGroup_urgent_filtered_months:
            month_start = month["month_start"]
            month_end = month["month_end"]
            relevant_days = [
                date
                for date in total_days_distribution
                if month_start
                <= datetime.strptime(date, "%Y-%m-%d").date()
                <= month_end
            ]
            relevant_days_count = len(relevant_days)
            corresponding_item_target = None
            for item_target in itemGroup_urgent_target_months:
                if item_target["item_group"] == month["item_group"]:
                    corresponding_item_target = item_target["item_target"]
                    break
            if corresponding_item_target is not None:
                total_target = relevant_days_count * corresponding_item_target
            else:
                total_target = 0
            updated_itemGroup_months.append(
                {
                    "month_start": month_start,
                    "month_end": month_end,
                    "item_group": month.get("item_group"),
                    "uom": month.get("uom"),
                    "brand": month.get("brand"),
                    "target": total_target,
                    "length": relevant_days_count,
                }
            )
        for filtered_month in itemGroup_urgent_filtered_months:
            for updated_month in updated_itemGroup_months:
                if (
                    filtered_month["month_start"] == updated_month["month_start"]
                    and filtered_month["month_end"] == updated_month["month_end"]
                    and updated_month["length"] > 0
                    and filtered_month["item_group"] == updated_month["item_group"]
                ):

                    filtered_month["target"] = (
                        (
                            updated_month["target"] / updated_month["length"]
                            - filtered_month["daily_target"]
                        )
                        * updated_month["length"]
                    ) + filtered_month["target"]
        
        #  ************************************************************************************** #
        #  **************************** Quarterly Item Group Logic ******************************** #
        itemGroup_urgent_filtered_months_for_quarter = []
        itemGroup_urgent_target_months_for_quarter = []
        for items in item_target_table:
            itemGroup_urgent_target_months_for_quarter.append(
                {
                    "item_group": items.item_group,
                    "item_target": items.quantity / len(total_days_distribution),
                }
            )
        fetch_sales_person_months_details_for_quarter = frappe.get_doc(
            "Sales Person", sales_person_name
        )
        if fetch_sales_person_months_details_for_quarter.custom_monthly_item_details:
            for (
                months
            ) in (
                fetch_sales_person_months_details_for_quarter.custom_monthly_item_details
            ):
                itemGroup_urgent_filtered_months_for_quarter.append(
                    {
                        "month_start": months.get("month_start_date"),
                        "month_end": months.get("month_end_date"),
                        "target": months.get("target"),
                        "daily_target": 100,
                        "item_group": months.get("item_group"),
                        "uom": months.get("uom"),
                        "brand": months.get("brand"),
                    }
                )
        modified_entry.custom_quarterly_item_details.clear()
        updated_itemGroup_months_for_quarter = []
        total_days_distribution = get_total_days
        for month in itemGroup_urgent_filtered_months_for_quarter:
            month_start = month["month_start"]
            month_end = month["month_end"]
            relevant_days = [
                date
                for date in total_days_distribution
                if month_start
                <= datetime.strptime(date, "%Y-%m-%d").date()
                <= month_end
            ]
            relevant_days_count = len(relevant_days)
            corresponding_item_target = None
            for item_target in itemGroup_urgent_target_months_for_quarter:
                if item_target["item_group"] == month["item_group"]:
                    corresponding_item_target = item_target["item_target"]
                    break
            if corresponding_item_target is not None:
                total_target = relevant_days_count * corresponding_item_target
            else:
                total_target = 0
            updated_itemGroup_months_for_quarter.append(
                {
                    "month_start": month_start,
                    "month_end": month_end,
                    "item_group": month.get("item_group"),
                    "uom": month.get("uom"),
                    "brand": month.get("brand"),
                    "target": total_target,
                    "length": relevant_days_count,
                }
            )
        for filtered_month in itemGroup_urgent_filtered_months_for_quarter:
            for updated_month in updated_itemGroup_months_for_quarter:
                if (
                    filtered_month["month_start"] == updated_month["month_start"]
                    and filtered_month["month_end"] == updated_month["month_end"]
                    and updated_month["length"] > 0
                    and filtered_month["item_group"] == updated_month["item_group"]
                ):

                    filtered_month["target"] = (
                        (
                            updated_month["target"] / updated_month["length"]
                            - filtered_month["daily_target"]
                        )
                        * updated_month["length"]
                    ) + filtered_month["target"]
        quarter_dict = [
            {"Q1": ["April", "May", "June"]},
            {"Q2": ["July", "August", "September"]},
            {"Q3": ["October", "November", "December"]},
            {"Q4": ["January", "February", "March"]},
        ]
        grouped_quarter_dict = []
        for dates in itemGroup_urgent_filtered_months_for_quarter:
            grouped_quarter_dict.append(
                {
                    "month": calendar.month_name[
                        datetime.strptime(
                            datetime.strftime(dates.get("month_start"), "%Y-%m-%d"),
                            "%Y-%m-%d",
                        ).month
                    ],
                    "target": dates.get("target"),
                    "brand": dates.get("brand"),
                    "item_group": dates.get("item_group"),
                    "uom": dates.get("uom")
                }
            )
        result_dict = defaultdict(lambda: {"months": [], "target": 0})
        for data in grouped_quarter_dict:
            key = (data['brand'], data['item_group'], data['uom'])
            result_dict[key]['months'].append(data['month'])
            result_dict[key]['target'] += data['target']
        result = []
        for key, value in result_dict.items():
            result.append({
                "month": value['months'],
                "target": value['target'],
                "brand": key[0],
                "item_group": key[1],
                "uom": key[2]
            })
        itemGroup_urgent_filtered_months_for_quarter = []
        itemGroup_urgent_target_months_for_quarter = []
        for items in item_target_table:
            itemGroup_urgent_target_months_for_quarter.append(
                {
                    "item_group": items.item_group,
                    "item_target": items.quantity / int(total_distribution_days),
                }
            )
        fetch_sales_person_months_details_for_quarter = frappe.get_doc(
            "Sales Person", sales_person_name
        )
        if fetch_sales_person_months_details_for_quarter.custom_monthly_item_details:
            for (
                months
            ) in (
                fetch_sales_person_months_details_for_quarter.custom_monthly_item_details
            ):
                itemGroup_urgent_filtered_months_for_quarter.append(
                    {
                        "month_start": months.get("month_start_date"),
                        "month_end": months.get("month_end_date"),
                        "target": months.get("target"),
                        "daily_target": 100,
                        "item_group": months.get("item_group"),
                        "uom": months.get("uom"),
                        "brand": months.get("brand"),
                    }
                )
        modified_entry.custom_monthly_item_details.clear()
        updated_itemGroup_months_for_quarter = []
        total_days_distribution = get_total_days
        for month in itemGroup_urgent_filtered_months_for_quarter:
            month_start = month["month_start"]
            month_end = month["month_end"]
            relevant_days = [
                date
                for date in total_days_distribution
                if month_start
                <= datetime.strptime(date, "%Y-%m-%d").date()
                <= month_end
            ]
            relevant_days_count = len(relevant_days)
            corresponding_item_target = None
            for item_target in itemGroup_urgent_target_months_for_quarter:
                if item_target["item_group"] == month["item_group"]:
                    corresponding_item_target = item_target["item_target"]
                    break
            if corresponding_item_target is not None:
                total_target = relevant_days_count * corresponding_item_target
            else:
                total_target = 0
            updated_itemGroup_months_for_quarter.append(
                {
                    "month_start": month_start,
                    "month_end": month_end,
                    "item_group": month.get("item_group"),
                    "uom": month.get("uom"),
                    "brand": month.get("brand"),
                    "target": total_target,
                    "length": relevant_days_count,
                }
            )
        for filtered_month in itemGroup_urgent_filtered_months_for_quarter:
            for updated_month in updated_itemGroup_months_for_quarter:
                if (
                    filtered_month["month_start"] == updated_month["month_start"]
                    and filtered_month["month_end"] == updated_month["month_end"]
                    and updated_month["length"] > 0
                    and filtered_month["item_group"] == updated_month["item_group"]
                ):

                    filtered_month["target"] = (
                        (
                            updated_month["target"] / updated_month["length"]
                            - filtered_month["daily_target"]
                        )
                        * updated_month["length"]
                    ) + filtered_month["target"]
        quarter_dict = [
            {"Q1": ["April", "May", "June"]},
            {"Q2": ["July", "August", "September"]},
            {"Q3": ["October", "November", "December"]},
            {"Q4": ["January", "February", "March"]},
        ]
        grouped_quarter_dict = []
        for dates in itemGroup_urgent_filtered_months_for_quarter:
            month_name = calendar.month_name[datetime.strptime(
                datetime.strftime(dates.get("month_start"), "%Y-%m-%d"),
                "%Y-%m-%d"
            ).month]
            quarter_name = None
            for quarter in quarter_dict:
                for q, months in quarter.items():
                    if month_name in months:
                        quarter_name = quarter.get(q)
                        break
                if quarter_name:
                    break

            grouped_quarter_dict.append(
                {
                    "month": month_name,
                    "quarter": quarter_name, 
                    "target": dates.get("target"),
                    "brand": dates.get("brand"),
                    "item_group": dates.get("item_group"),
                    "uom": dates.get("uom")
                }
            )

        result_dict = defaultdict(lambda: {"months": [], "target": 0, "quarter": None})
        for data in grouped_quarter_dict:
            key = (data['brand'], data['item_group'], data['uom'])
            result_dict[key]['months'].append(data['month'])
            result_dict[key]['target'] += data['target']
            result_dict[key]['quarter'] = data['quarter']
        result = []
        for key, value in result_dict.items():
            result.append({
                "first_month": frappe.get_doc("Months Master", value['quarter'][0]).month_start,
                "last_month": frappe.get_doc("Months Master", value['quarter'][-1]).month_end,
                "target": value['target'],
                "brand": key[0],
                "item_group": key[1],
                "uom": key[2]
            })
        #  ************************************************************************************** #
        #  **************************** Appending Data in Child Tabke *************************** #
        for item_group_data in final_itemgroup_output:
            modified_entry.append(
                "custom_daily_item_group_details",
                {
                    "brand": item_group_data.get("brand"),
                    "date": item_group_data.get("from_date"),
                    "to_date": item_group_data.get("to_date"),
                    "target": item_group_data.get("target"),
                    "included_sundays": include_sundays,
                    "consider_holiday_list": consider_holiday_list,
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
        for item_group_data in itemGroup_urgent_filtered_months:
            modified_entry.append(
                "custom_monthly_item_details",
                {
                    "brand": item_group_data.get("brand"),
                    "item_group": item_group_data.get("item_group"),
                    "uom": item_group_data.get("uom"),
                    "month_start_date": item_group_data.get("month_start"),
                    "month_end_date": item_group_data.get("month_end"),
                    "target": item_group_data.get("target"),
                },
            )
        for data in result:
            modified_entry.append(
                "custom_quarterly_item_details",
                {
                    "brand": data.get("brand"),
                    "item_group": data.get("item_group"),
                    "uom": data.get("uom"),
                    "quarter_start_date": data.get("first_month"),
                    "quarter_end_date": data.get("last_month"),
                    "target": data.get("target"),
                },
            )
    modified_entry.save()
