# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
import json
from frappe.model.document import Document
from datetime import datetime, timedelta, date
from collections import defaultdict
from dateutil import relativedelta
import calendar
from frappe.utils import today

class SalesPersonTargetAllocation(Document):
    def validate(self):
        # pass
        list_of_holidays = []
        holiday_list = frappe.get_doc("Holiday List", self.holiday_list, as_dict=True)
        for data in holiday_list.holidays:
            list_of_holidays.append({"holiday_date": str(data.holiday_date)})

        # **************Getting Total Days*****************#
        getting_total_days = frappe.call(
            "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.get_total_days",
            include_sundays=self.include_sundays,
            from_date=self.from_date,
            to_date=self.to_date,
        )

        # **************Filtering Out Holidays*****************#
        filter_holidays = frappe.call(
            "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.filter_holidays",
            list_of_holidays=list_of_holidays,
            from_date=self.from_date,
            end_date=self.to_date,
        )

        # **************Filtering Out Holiday Date From Total Days*****************#
        filtered_dates = []
        # Loop through each date in getting_total_days["dates"]
        for date in getting_total_days["dates"]:
            # Check if the current date is not in the list of holidays
            if date not in filter_holidays:
                filtered_dates.append(date)
        getting_total_days["dates"] = filtered_dates

        # **************WeekStarts and WeekEnds Calculation*****************#
        weeks_data = frappe.call(
            "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.get_weeks_with_dates",
            dates_str=filtered_dates,
            holiday_list=filter_holidays,
        )

        # **************calculate targets*****************#
        for items in self.item_target_table:
            calculating_targets = frappe.call(
                "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.calculate_targets",
                dates_info=weeks_data["weeks"],
                current_date=self.from_date,
                end_date=self.to_date,
                itemGroup=items.item_group,
                uom=items.uom,
                daily_quantity=items.quantity,
                lead_target=self.lead_target,
                sales_person=self.sales_person
            )
            today = datetime.today().strftime('%Y-%m-%d')
            Todays_Records = []

            # Assuming calculating_targets is a dictionary with 'dates_info' as a key
            for record in calculating_targets['dates_info']:
                # Check if today is in the 'dates' list of the current record
                if today in record['dates']:
                    Todays_Records.append(record)
                else:
                    print("No information for today in this record.")
            Todays_Quantity_Records = []
            Todays_Lead_Records = []
            for record in Todays_Records:
                # Create dictionaries for each list based on the desired fields
                list1_record = {
                    "item_group": record.get("item_group"),
                    "uom": record.get("uom"),
                    "weekStart": record.get("weekStart"),
                    "weekEnd": record.get("weekEnd"),
                    "dates": record.get("dates"),
                    "daily_quantity_target": record.get("daily_quantity_target"),
                    "weekly_quantity_target": record.get("weekly_quantity_target"),
                    "monthly_quantity_target": record.get("monthly_quantity_target"),
                    "sales_person": record.get("sales_person")
                }
                
                list2_record = {
                    "weekStart": record.get("weekStart"),
                    "weekEnd": record.get("weekEnd"),
                    "dates": record.get("dates"),
                    "daily_lead_target": record.get("daily_lead_target"),
                    "weekly_lead_target": record.get("weekly_lead_target"),
                    "monthly_lead_target": record.get("monthly_lead_target"),
                    "sales_person": record.get("sales_person")
                }
                
                # Append the records to the respective lists
                Todays_Quantity_Records.append(list1_record)
                Todays_Lead_Records.append(list2_record)
            for data in Todays_Quantity_Records:
                # Ensure the sales person document exists
                try:
                    sales_person_doc = frappe.get_doc("Sales Person", data["sales_person"])

                    # Append new rows to the child table
                    sales_person_doc.append('custom_quantity_target_details', {
                        "item_group": data['item_group'],
                        "daily_quantity": data.get('daily_quantity_target'),
                        "weekly_quantity_target": data.get('weekly_quantity_target'),
                        "uom": data.get('uom'),
                        "monthly_quantity_target": data.get('monthly_quantity_target')
                    })

                    # Save the document
                    sales_person_doc.save()
                    frappe.db.commit()
                except Exception as e:
                    print(f"Error processing sales person {data['sales_person']}: {e}")
            for data in Todays_Lead_Records:
                # Ensure the sales person document exists
                try:
                    sales_person_doc = frappe.get_doc("Sales Person", data["sales_person"])
                    sales_person_employee_id = sales_person_doc.get("employee")
                    sales_person_user_id = frappe.get_doc("Employee", sales_person_employee_id)
                    lead_record_count_today = frappe.db.count(
                        "Lead",
                        filters={
                            "lead_owner": sales_person_user_id.user_id,
                            "creation": ["between", [today + " 00:00:00", today + " 23:59:59"]]
                        }
                    )
                    lead_record_count_weekly = frappe.db.count(
                        "Lead",
                        filters={
                            "lead_owner": sales_person_user_id.user_id,
                            "creation": ["between", [today + " 00:00:00", today + " 23:59:59"]]
                        }
                    )
                    
                    # Clear existing rows in the child table (if needed)
                    sales_person_doc.custom_lead_target_details = []

                    # Append new rows to the child table
                    sales_person_doc.append('custom_lead_target_details', {
                        "daily_lead_target": data['daily_lead_target'],
                        "daily_lead_acheived": lead_record_count_today,
                        "weekly_lead_target": data.get('weekly_lead_target'),
                        "monthly_lead_target": data.get('monthly_lead_target')
                    })

                    # Save the document
                    sales_person_doc.save()
                    frappe.db.commit()
                except Exception as e:
                    print(f"Error processing sales person {data['sales_person']}: {e}")



# Gives Total Days based on Sundays(Inclusive or Exclusive)
@frappe.whitelist()
def get_total_days(include_sundays, from_date, to_date):
    # Parse the dates
    start_date = datetime.strptime(from_date, "%Y-%m-%d")
    end_date = datetime.strptime(to_date, "%Y-%m-%d")

    # Initialize the list for all dates
    all_dates = []

    # Loop through the date range
    current_date = start_date

    # For including Sundays
    if include_sundays == 1 or include_sundays == "1":
        while current_date <= end_date:
            all_dates.append(current_date.strftime("%Y-%m-%d"))
            current_date += timedelta(days=1)
        return {"dates": all_dates}
    # For Excluding Sundays
    if include_sundays == "0" or include_sundays == 0:
        while current_date <= end_date:
            if current_date.weekday() != 6:  # Exclude Sundays
                all_dates.append(current_date.strftime("%Y-%m-%d"))
            current_date += timedelta(days=1)
        return {"dates": all_dates}


# Gives the Holiday_List Dates List
@frappe.whitelist()
def filter_holidays(list_of_holidays, from_date, end_date):
    # Convert string dates to datetime objects
    start_date = datetime.strptime(from_date, "%Y-%m-%d")
    end_date = datetime.strptime(end_date, "%Y-%m-%d")

    # # If passed as a JSON string, convert it back to a list
    if isinstance(list_of_holidays, str):
        list_of_holidays = frappe.parse_json(list_of_holidays)
        # print(list_of_holidays)

    # # Filter holidays within the date range
    filtered_holiday_dates = [
        holiday["holiday_date"]
        for holiday in list_of_holidays
        if start_date
        <= datetime.strptime(holiday["holiday_date"], "%Y-%m-%d")
        <= end_date
    ]
    return filtered_holiday_dates


# Fetches the weekdays of the given in the from and to range
@frappe.whitelist()
def get_weeks_with_dates(dates_str, holiday_list):
    if isinstance(holiday_list, str):
        holiday_list = frappe.parse_json(holiday_list)
    if isinstance(dates_str, str):
        dates_str = frappe.parse_json(dates_str)
    # Convert strings to datetime objects
    dates = [datetime.strptime(date_str, "%Y-%m-%d") for date_str in dates_str]
    holidays = [
        datetime.strptime(holiday_str, "%Y-%m-%d") for holiday_str in holiday_list
    ]
    dates.sort()

    weeks = []
    current_week = {}

    if dates:
        start_date = dates[0] - timedelta(
            days=dates[0].weekday() + 1
        )  # Start of the first week (Monday)
        end_date = start_date + timedelta(days=6)  # End of the first week (Sunday)

        for date in dates:
            if date > end_date:
                weeks.append(
                    {
                        "weekStart": start_date.strftime("%Y-%m-%d"),
                        "weekEnd": end_date.strftime("%Y-%m-%d"),
                        "dates": [
                            (start_date + timedelta(days=i)).strftime("%Y-%m-%d")
                            for i in range((end_date - start_date).days + 1)
                        ],
                        "holidays": [
                            d.strftime("%Y-%m-%d")
                            for d in holidays
                            if start_date <= d <= end_date
                        ],
                    }
                )

                # Start a new week
                start_date = end_date + timedelta(days=1)
                end_date = start_date + timedelta(days=6)

            # Update the week end date
            end_date = max(end_date, date)

        # Append the last week
        weeks.append(
            {
                "weekStart": start_date.strftime("%Y-%m-%d"),
                "weekEnd": end_date.strftime("%Y-%m-%d"),
                "holidays": [
                    d.strftime("%Y-%m-%d")
                    for d in holidays
                    if start_date <= d <= end_date
                ],
                "dates": [
                    (start_date + timedelta(days=i)).strftime("%Y-%m-%d")
                    for i in range((end_date - start_date).days + 1)
                ],
            }
        )

    return {"weeks": weeks}

@frappe.whitelist()
def calculate_targets(
    sales_person,
    dates_info,
    current_date,
    end_date,
    itemGroup,
    uom,
    daily_quantity=0,
    lead_target=0,
):
    # Process dates_info
    if isinstance(dates_info, str):
        dates_info = json.loads(dates_info)

    current_date = datetime.strptime(current_date, "%Y-%m-%d").date()
    end_date = datetime.strptime(end_date, "%Y-%m-%d").date()

    unique_months = set()
    start = current_date
    while start <= end_date:
        unique_months.add((start.year, start.month))
        start += relativedelta.relativedelta(months=1)

    incomplete_months = []
    for year, month in unique_months:
        last_day_of_month = calendar.monthrange(year, month)[1]
        last_day_date = date(year, month, last_day_of_month)
        if last_day_date > end_date:
            formatted_month = f"{year}-{month:02d}"
            incomplete_months.append(formatted_month)

    for week in dates_info:
        week_start = datetime.strptime(week["weekStart"], "%Y-%m-%d").date()
        week_end = datetime.strptime(week["weekEnd"], "%Y-%m-%d").date()

        remaining_days = [
            datetime.strptime(date_str, "%Y-%m-%d").date()
            for date_str in week["dates"]
            if current_date <= datetime.strptime(date_str, "%Y-%m-%d").date() <= end_date
        ]

        remaining_days = [
            day for day in remaining_days
            if day.strftime("%Y-%m-%d") not in week["holidays"]
        ]

        weekly_lead_target = len(remaining_days) * int(lead_target)
        weekly_quantity_target = len(remaining_days) * int(daily_quantity)
        week["weekly_lead_target"] = weekly_lead_target
        week["dates"] = [day.strftime("%Y-%m-%d") for day in remaining_days]
        week["daily_lead_target"] = int(lead_target)
        week["daily_quantity_target"] = int(daily_quantity)
        week["weekly_quantity_target"] = int(weekly_quantity_target)
        week["uom"] = uom
        week["item_group"] = itemGroup
        week["sales_person"] = sales_person

    for week in dates_info:
        week_start_date = datetime.strptime(week["weekStart"], "%Y-%m-%d").date()
        week_end_date = datetime.strptime(week["weekEnd"], "%Y-%m-%d").date()

        week_start_month = f"{week_start_date.year}-{week_start_date.month:02d}"
        week_end_month = f"{week_end_date.year}-{week_end_date.month:02d}"

        if week_start_month in incomplete_months or week_end_month in incomplete_months:
            week["monthly_lead_target"] = None
            week["monthly_quantity_target"] = None
        else:
            month_lead_target = sum(
                week["weekly_lead_target"]
                for week in dates_info
                if f"{datetime.strptime(week["weekStart"], '%Y-%m-%d').year}-{datetime.strptime(week["weekStart"], '%Y-%m-%d').month:02d}"
                not in incomplete_months
            )
            month_quantity_target = sum(
                week["weekly_quantity_target"]
                for week in dates_info
                if f"{datetime.strptime(week["weekStart"], '%Y-%m-%d').year}-{datetime.strptime(week["weekStart"], '%Y-%m-%d').month:02d}"
                not in incomplete_months
            )
            week["monthly_lead_target"] = month_lead_target
            week["monthly_quantity_target"] = month_quantity_target

    return {
        "dates_info": dates_info,
        "incomplete_months": incomplete_months,
    }



