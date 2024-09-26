# # Copyright (c) 2024, Sanskar and contributors
# # For license information, please see license.txt

import frappe
import json
from frappe.model.document import Document
from datetime import datetime, timedelta
from collections import defaultdict
from dateutil import relativedelta
import calendar
from frappe.utils import today


class SalesPersonTargetAllocation(Document):
    first_day_of_the_week = frappe.get_system_settings("first_day_of_the_week")

    # def after_insert(self):
    #     Daily_Lead_Target_Data = self.daily_lead_targets()
    #     for targets in Daily_Lead_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_lead",
    #             {"date": targets.get("date"), "target": targets.get("lead_target")},
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()
    #     Weekly_Lead_Target_Data = self.get_weeks_between_dates(
    #         self.first_day_of_the_week
    #     )
    #     for targets in Weekly_Lead_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_weekly_lead_details",
    #             {
    #                 "week_start": targets.get("weekStart"),
    #                 "week_end": targets.get("weekEnd"),
    #                 "date_range": str(targets.get("dates")),
    #                 "target": targets.get("lead_target"),
    #             },
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()
    #     Monthly_Lead_Target_Data = self.generate_dynamic_date_lists()
    #     for targets in Monthly_Lead_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_monthly_lead_details",
    #             {
    #                 "month_start": targets.get("month_start_date"),
    #                 "month_end": targets.get("month_end_date"),
    #                 "target": targets.get("lead_value"),
    #                 "date_range": str(targets.get("dates")),
    #             },
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()
    #     Quarterly_Lead_Target_Data = self.generate_quarterly_date_lists()
    #     for targets in Quarterly_Lead_Target_Data:
    #         # Skip if quarter_start_date is None
    #         if targets.get("quarter_start_date") is None:
    #             continue

    #         # Fetch the Sales Person document
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )

    #         # Append the target details
    #         sales_person_target_update.append(
    #             "custom_quarterly_lead_details",
    #             {
    #                 "quarter_start_date": targets.get("quarter_start_date"),
    #                 "quarter_end_date": targets.get("quarter_end_date"),
    #                 "target": targets.get("lead_value"),
    #                 "date_range": str(targets.get("dates")),
    #             },
    #         )

    #         # Save the document after appending
    #         sales_person_target_update.save()

    #     # Commit the transaction
    #     frappe.db.commit()
    #     Yearly_Lead_Target_Data = self.generate_yearly_data()
    #     for targets in Yearly_Lead_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_yearly_lead_details",
    #             {
    #                 "year_start_date": targets.get("year_start_date"),
    #                 "year_end_date": targets.get("year_end_date"),
    #                 "target": targets.get("lead_value"),
    #                 "date_range": str(targets.get("dates")),
    #             },
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()
    #     Daily_Item_Group_Target_Data = self.daily_item_targets()
    #     for targets in Daily_Item_Group_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_daily_item_group_details",
    #             {
    #                 "item_group": targets.get("itemGroup"),
    #                 "uom": targets.get("uom"),
    #                 "date": targets.get("date"),
    #                 "target": targets.get("target"),
    #             },
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()
    #     Weekly_Item_Group_Target_Data = self.get_weeks_between_dates_item_group(
    #         self.first_day_of_the_week
    #     )
    #     for targets in Weekly_Item_Group_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_weekly_item_details",
    #             {
    #                 "item_group": targets.get("itemGroup"),
    #                 "uom": targets.get("uom"),
    #                 "week_start": targets.get("weekStart"),
    #                 "week_end": targets.get("weekEnd"),
    #                 "target": targets.get("item_target"),
    #                 "date_range": str(targets.get("dates")),
    #             },
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()
    #     Monthly_Item_Group_Target_Data = self.generate_dynamic_date_lists_item_group()
    #     for targets in Monthly_Item_Group_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_monthly_item_details",
    #             {
    #                 "item_group": targets.get("itemGroup"),
    #                 "uom": targets.get("uom"),
    #                 "month_start_date": targets.get("month_start_date"),
    #                 "month_end_date": targets.get("month_end_date"),
    #                 "target": targets.get("itemValue"),
    #                 "date_range": str(targets.get("dates")),
    #             },
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()
    #     Quarterly_Item_Target_Data = self.generate_quarterly_date_lists_item()
    #     for targets in Quarterly_Item_Target_Data:
    #         # Skip if quarter_start_date is None
    #         if targets.get("quarter_start_date") is None:
    #             continue

    #         # Fetch the Sales Person document
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )

    #         # Append the target details
    #         sales_person_target_update.append(
    #             "custom_quarterly_item_details",
    #             {
    #                 "quarter_start_date": targets.get("quarter_start_date"),
    #                 "quarter_end_date": targets.get("quarter_end_date"),
    #                 "item_group": targets.get("itemGroup"),
    #                 "uom": targets.get("uom"),
    #                 "target": targets.get("item_value"),
    #                 "date_range": str(targets.get("dates")),
    #             },
    #         )

    #         # Save the document after appending
    #         sales_person_target_update.save()
    #     Yearly_Item_Target_Data = self.generate_yearly_data_item()
    #     for targets in Yearly_Item_Target_Data:
    #         sales_person_target_update = frappe.get_doc(
    #             "Sales Person", self.sales_person
    #         )
    #         sales_person_target_update.append(
    #             "custom_yearly_item_details",
    #             {
    #                 "year_start_date": targets.get("year_start_date"),
    #                 "year_end_date": targets.get("year_end_date"),
    #                 "item_group": targets.get("itemGroup"),
    #                 "uom": targets.get("uom"),
    #                 "target": targets.get("item_value"),
    #                 "date_range": str(targets.get("dates")),
    #             },
    #         )
    #         sales_person_target_update.save()
    #     frappe.db.commit()

    # def generate_yearly_data(self):
    #     # Get the list of total days excluding holidays and optionally Sundays
    #     total_days_list = self.get_total_days_list()

    #     # Convert total_days_list to date objects for processing
    #     total_days_list_dates = [
    #         datetime.strptime(date_str, "%Y-%m-%d").date()
    #         for date_str in total_days_list
    #     ]

    #     lead_num = self.lead_target  # Assuming lead_target is defined in the object
    #     if not total_days_list_dates:
    #         raise ValueError(
    #             "No valid dates available in the range after applying filters."
    #         )

    #     to_date = total_days_list_dates[-1]
    #     from_date = total_days_list_dates[0]

    #     # Initialize lists to store the dates for each year
    #     date_lists = []
    #     date_details_list = []  # List to store detailed year-wise information
    #     all_dates = []

    #     # Loop through each year in the range
    #     current_year = from_date.year
    #     while current_year <= to_date.year:
    #         # Set the start and end date for the current year
    #         year_start_date = datetime(current_year, 1, 1).date()
    #         year_end_date = datetime(current_year, 12, 31).date()
    #         # Use to_date if it's within the year
    #         current_end_date = min(year_end_date, to_date)

    #         # Create the list for the current year
    #         year_list = []
    #         for day in total_days_list_dates:
    #             if year_start_date <= day <= current_end_date:
    #                 year_list.append(day.strftime("%Y-%m-%d"))
    #                 all_dates.append(day.strftime("%Y-%m-%d"))

    #         year_list_length = len(year_list)
    #         lead_value = year_list_length * lead_num

    #         # Add the year list to date_lists
    #         date_lists.append(year_list)

    #         # Add to date_details_list
    #         date_details_list.append(
    #             {
    #                 "year_start_date": year_start_date.strftime("%Y-%m-%d"),
    #                 "year_end_date": year_end_date.strftime("%Y-%m-%d"),
    #                 "dates": year_list,
    #                 "lead_value": lead_value,  # Add the calculated lead value to the dictionary
    #             }
    #         )

    #         # Move to the next year
    #         current_year += 1

    #     # Return both the merged list and the detailed list
    #     return date_details_list

    # def generate_dynamic_date_lists(self):
    #     # Get the list of total days excluding holidays and optionally Sundays
    #     total_days_list = self.get_total_days_list()

    #     # Convert total_days_list to date objects for processing
    #     total_days_list_dates = [
    #         datetime.strptime(date_str, "%Y-%m-%d").date()
    #         for date_str in total_days_list
    #     ]

    #     lead_num = self.lead_target  # Assuming lead_target is defined in the object
    #     if not total_days_list_dates:
    #         raise ValueError(
    #             "No valid dates available in the range after applying filters."
    #         )

    #     to_date = total_days_list_dates[-1]
    #     from_date = total_days_list_dates[0]

    #     # Initialize lists to store the dates for each month
    #     date_lists = []
    #     date_details_list = []  # List to store detailed month-wise information
    #     all_dates = []

    #     # Function to get the last day of the month
    #     def end_of_month(date):
    #         return date.replace(day=calendar.monthrange(date.year, date.month)[1])

    #     # Loop through each month in the range
    #     current_start_date = from_date
    #     while current_start_date <= to_date:
    #         # Determine the end of the current month
    #         current_end_of_month = end_of_month(current_start_date)
    #         # Use to_date if it's within the month
    #         current_end_date = min(current_end_of_month, to_date)

    #         # Create the list for the current month
    #         month_list = []
    #         for day in total_days_list_dates:
    #             if current_start_date <= day <= current_end_date:
    #                 month_list.append(day.strftime("%Y-%m-%d"))
    #                 all_dates.append(day.strftime("%Y-%m-%d"))

    #         month_list_length = len(month_list)
    #         lead_value = month_list_length * lead_num

    #         # Add the month list to date_lists
    #         date_lists.append(month_list)

    #         # Add to date_details_list
    #         date_details_list.append(
    #             {
    #                 "month_start_date": month_list[0] if month_list else None,
    #                 "month_end_date": month_list[-1] if month_list else None,
    #                 "dates": month_list,
    #                 "lead_value": lead_value,
    #             }
    #         )

    #         # Move to the next month
    #         next_month = current_start_date.month + 1
    #         next_year = current_start_date.year
    #         if next_month > 12:
    #             next_month = 1
    #             next_year += 1
    #         current_start_date = datetime(next_year, next_month, 1).date()

    #     # Return both the merged list and the detailed list
    #     return date_details_list

    # def generate_quarterly_date_lists(self):
    #     # Get the list of total days excluding holidays and optionally Sundays
    #     total_days_list = self.get_total_days_list()

    #     # Convert total_days_list to date objects for processing
    #     total_days_list_dates = [
    #         datetime.strptime(date_str, "%Y-%m-%d").date()
    #         for date_str in total_days_list
    #     ]

    #     lead_num = self.lead_target  # Assuming lead_target is defined in the object
    #     if not total_days_list_dates:
    #         raise ValueError(
    #             "No valid dates available in the range after applying filters."
    #         )

    #     to_date = total_days_list_dates[-1]
    #     from_date = total_days_list_dates[0]

    #     # Define the start and end dates for each quarter
    #     quarters = [
    #         {
    #             "quarter": "Q1",
    #             "start": datetime(from_date.year, 1, 1).date(),
    #             "end": datetime(from_date.year, 3, 31).date(),
    #         },
    #         {
    #             "quarter": "Q2",
    #             "start": datetime(from_date.year, 4, 1).date(),
    #             "end": datetime(from_date.year, 6, 30).date(),
    #         },
    #         {
    #             "quarter": "Q3",
    #             "start": datetime(from_date.year, 7, 1).date(),
    #             "end": datetime(from_date.year, 9, 30).date(),
    #         },
    #         {
    #             "quarter": "Q4",
    #             "start": datetime(from_date.year, 10, 1).date(),
    #             "end": datetime(from_date.year, 12, 31).date(),
    #         },
    #     ]

    #     # Initialize lists to store the dates for each quarter
    #     date_lists = []
    #     date_details_list = []  # List to store detailed quarter-wise information
    #     all_dates = []

    #     # Loop through each quarter in the range
    #     for quarter in quarters:
    #         current_start_date = quarter["start"]
    #         current_end_date = min(quarter["end"], to_date)

    #         # Create the list for the current quarter
    #         quarter_list = []
    #         for day in total_days_list_dates:
    #             if current_start_date <= day <= current_end_date:
    #                 quarter_list.append(day.strftime("%Y-%m-%d"))
    #                 all_dates.append(day.strftime("%Y-%m-%d"))

    #         quarter_list_length = len(quarter_list)
    #         lead_value = quarter_list_length * lead_num

    #         # Add the quarter list to date_lists
    #         date_lists.append(quarter_list)

    #         # Add to date_details_list
    #         date_details_list.append(
    #             {
    #                 "quarter": quarter["quarter"],
    #                 "quarter_start_date": quarter_list[0] if quarter_list else None,
    #                 "quarter_end_date": quarter_list[-1] if quarter_list else None,
    #                 "dates": quarter_list,
    #                 "lead_value": lead_value,  # Add the calculated lead value to the dictionary
    #             }
    #         )

    #     # Return both the merged list and the detailed list
    #     return date_details_list

    # def months_between(start_date, end_date):
    #     """Calculate the number of months between two dates."""
    #     start_year, start_month = start_date.year, start_date.month
    #     end_year, end_month = end_date.year, end_date.month
    #     return (end_year - start_year) * 12 + end_month - start_month

    # def end_of_month(date):
    #     """Get the last day of the month for a given date."""
    #     last_day = calendar.monthrange(date.year, date.month)[1]
    #     return date.replace(day=last_day)

    # def get_holidays(self):
    #     holidays_list = []
    #     holiday_record = frappe.get_doc("Holiday List", self.holiday_list)
    #     for holiday in holiday_record.holidays:
    #         holidays_list.append(
    #             datetime.strptime(str(holiday.holiday_date), "%Y-%m-%d").date()
    #         )
    #     return holidays_list

    # def get_total_days_list(self):
    #     holidays_list = []
    #     if self.consider_holiday_list == 1:
    #         holidays_list = self.get_holidays()
    #     else:
    #         holidays_list = []
    #     holidays_list_str = [holiday.strftime("%Y-%m-%d") for holiday in holidays_list]
    #     from_date = datetime.strptime(str(self.from_date), "%Y-%m-%d")
    #     to_date = datetime.strptime(str(self.to_date), "%Y-%m-%d")

    #     total_days_list = []
    #     current_date = from_date

    #     # Iterate over the date range
    #     while current_date <= to_date:
    #         current_date_str = current_date.strftime("%Y-%m-%d")
    #         if current_date.weekday() == 6:
    #             if self.include_sundays == 1:
    #                 total_days_list.append(current_date_str)
    #         else:
    #             if current_date_str not in holidays_list_str:
    #                 total_days_list.append(current_date_str)

    #         current_date += timedelta(days=1)
    #     return total_days_list

    # def daily_lead_targets(self):
    #     total_days = self.get_total_days_list()
    #     lead_target_value = self.lead_target
    #     daily_lead_target_list = []
    #     for day in range(0, len(total_days)):
    #         daily_lead_target_list.append(
    #             {"date": total_days[day], "lead_target": lead_target_value}
    #         )
    #     return daily_lead_target_list

    # def get_weeks_between_dates(self, first_day_of_the_week):
    #     total_days = self.get_total_days_list()
    #     from_date = datetime.strptime(str(self.from_date), "%Y-%m-%d")
    #     to_date = datetime.strptime(str(self.to_date), "%Y-%m-%d")

    #     week_start_day = first_day_of_the_week.lower().capitalize()
    #     days_of_week = [
    #         "Monday",
    #         "Tuesday",
    #         "Wednesday",
    #         "Thursday",
    #         "Friday",
    #         "Saturday",
    #         "Sunday",
    #     ]

    #     if week_start_day not in days_of_week:
    #         raise ValueError(f"Invalid start day of the week: {week_start_day}")

    #     start_day_index = days_of_week.index(week_start_day)

    #     # Adjust the from_date to match the first day of the week
    #     while from_date.weekday() != start_day_index:
    #         from_date -= timedelta(days=1)

    #     weeks_list = []
    #     current_start = from_date

    #     while current_start <= to_date:
    #         current_end = current_start + timedelta(days=6)

    #         if current_end > to_date:
    #             current_end = to_date

    #         # Get the dates for the current week
    #         week_dates = [
    #             (current_start + timedelta(days=i)).strftime("%Y-%m-%d")
    #             for i in range((current_end - current_start).days + 1)
    #         ]

    #         # Filter week_dates based on total_days
    #         filtered_week_dates = [date for date in week_dates if date in total_days]

    #         # Only append if there are valid dates in this week
    #         if filtered_week_dates:
    #             weeks_list.append(
    #                 {
    #                     "weekStart": filtered_week_dates[0],
    #                     "weekEnd": filtered_week_dates[-1],
    #                     "dates": filtered_week_dates,
    #                     "lead_target": self.lead_target * len(filtered_week_dates),
    #                 }
    #             )

    #         current_start = current_end + timedelta(days=1)
    #     return weeks_list

    # def daily_item_targets(self):
    #     total_days = self.get_total_days_list()
    #     overall_daily_item_target_list = []

    #     for items in self.item_target_table:
    #         lead_target_value = self.lead_target
    #         daily_item_target_list = []

    #         for day in range(len(total_days)):
    #             daily_item_target_list.append(
    #                 {
    #                     "date": total_days[day],
    #                     "uom": items.uom,
    #                     "itemGroup": items.item_group,
    #                     "target": items.quantity,
    #                 }
    #             )
    #         overall_daily_item_target_list.extend(daily_item_target_list)

    #     # Return the accumulated list for all items
    #     return overall_daily_item_target_list

    # def get_weeks_between_dates_item_group(self, first_day_of_the_week):
    #     total_days = self.get_total_days_list()
    #     from_date = datetime.strptime(str(self.from_date), "%Y-%m-%d")
    #     to_date = datetime.strptime(str(self.to_date), "%Y-%m-%d")

    #     week_start_day = first_day_of_the_week.lower().capitalize()
    #     days_of_week = [
    #         "Monday",
    #         "Tuesday",
    #         "Wednesday",
    #         "Thursday",
    #         "Friday",
    #         "Saturday",
    #         "Sunday",
    #     ]

    #     if week_start_day not in days_of_week:
    #         raise ValueError(f"Invalid start day of the week: {week_start_day}")

    #     start_day_index = days_of_week.index(week_start_day)

    #     # Adjust the from_date to match the first day of the week
    #     while from_date.weekday() != start_day_index:
    #         from_date -= timedelta(days=1)

    #     weeks_list = []
    #     current_start = from_date

    #     while current_start <= to_date:
    #         current_end = current_start + timedelta(days=6)

    #         if current_end > to_date:
    #             current_end = to_date

    #         # Get the dates for the current week
    #         week_dates = [
    #             (current_start + timedelta(days=i)).strftime("%Y-%m-%d")
    #             for i in range((current_end - current_start).days + 1)
    #         ]

    #         # Filter week_dates based on total_days
    #         filtered_week_dates = [date for date in week_dates if date in total_days]

    #         # Only append if there are valid dates in this week
    #         if filtered_week_dates:
    #             for items in self.item_target_table:
    #                 weeks_list.append(
    #                     {
    #                         "weekStart": filtered_week_dates[0],
    #                         "weekEnd": filtered_week_dates[-1],
    #                         "dates": filtered_week_dates,
    #                         "item_target": items.quantity * len(filtered_week_dates),
    #                         "itemGroup": items.item_group,
    #                         "uom": items.uom,
    #                     }
    #                 )

    #         current_start = current_end + timedelta(days=1)
    #     return weeks_list

    # def generate_dynamic_date_lists_item_group(self):
    #     # Get the list of total days excluding holidays and optionally Sundays
    #     total_days_list = self.get_total_days_list()

    #     # Convert total_days_list to date objects for processing
    #     total_days_list_dates = [
    #         datetime.strptime(date_str, "%Y-%m-%d").date()
    #         for date_str in total_days_list
    #     ]

    #     if not total_days_list_dates:
    #         raise ValueError(
    #             "No valid dates available in the range after applying filters."
    #         )

    #     to_date = total_days_list_dates[-1]
    #     from_date = total_days_list_dates[0]

    #     # Initialize lists to store the dates for each month
    #     date_details_list = []  # List to store detailed month-wise information
    #     all_dates = []

    #     # Function to get the last day of the month
    #     def end_of_month(date):
    #         return date.replace(day=calendar.monthrange(date.year, date.month)[1])

    #     # Loop through each item in item_target_table
    #     for items in self.item_target_table:
    #         current_start_date = from_date  # Reset start date for each item group

    #         # Loop through each month in the range for the current item
    #         while current_start_date <= to_date:
    #             # Determine the end of the current month
    #             current_end_of_month = end_of_month(current_start_date)
    #             # Use to_date if it's within the month
    #             current_end_date = min(current_end_of_month, to_date)

    #             # Create the list for the current month
    #             month_list = [
    #                 day.strftime("%Y-%m-%d")
    #                 for day in total_days_list_dates
    #                 if current_start_date <= day <= current_end_date
    #             ]
    #             all_dates.extend(month_list)

    #             month_list_length = len(month_list)
    #             item_target_value = month_list_length * items.quantity

    #             # Add to date_details_list
    #             date_details_list.append(
    #                 {
    #                     "month_start_date": month_list[0] if month_list else None,
    #                     "month_end_date": month_list[-1] if month_list else None,
    #                     "dates": month_list,
    #                     "itemValue": item_target_value,
    #                     "itemGroup": items.item_group,
    #                     "uom": items.uom,
    #                 }
    #             )

    #             # Move to the next month
    #             next_month = current_start_date.month + 1
    #             next_year = current_start_date.year
    #             if next_month > 12:
    #                 next_month = 1
    #                 next_year += 1
    #             current_start_date = datetime(next_year, next_month, 1).date()

    #     # Return the detailed list with the correct values for each item group
    #     return date_details_list

    # def generate_quarterly_date_lists_item(self):
    #     # Get the list of total days excluding holidays and optionally Sundays
    #     total_days_list = self.get_total_days_list()

    #     # Convert total_days_list to date objects for processing
    #     total_days_list_dates = [
    #         datetime.strptime(date_str, "%Y-%m-%d").date()
    #         for date_str in total_days_list
    #     ]

    #     if not total_days_list_dates:
    #         raise ValueError(
    #             "No valid dates available in the range after applying filters."
    #         )

    #     to_date = total_days_list_dates[-1]
    #     from_date = total_days_list_dates[0]

    #     # Define the start and end dates for each quarter
    #     quarters = [
    #         {
    #             "quarter": "Q1",
    #             "start": datetime(from_date.year, 1, 1).date(),
    #             "end": datetime(from_date.year, 3, 31).date(),
    #         },
    #         {
    #             "quarter": "Q2",
    #             "start": datetime(from_date.year, 4, 1).date(),
    #             "end": datetime(from_date.year, 6, 30).date(),
    #         },
    #         {
    #             "quarter": "Q3",
    #             "start": datetime(from_date.year, 7, 1).date(),
    #             "end": datetime(from_date.year, 9, 30).date(),
    #         },
    #         {
    #             "quarter": "Q4",
    #             "start": datetime(from_date.year, 10, 1).date(),
    #             "end": datetime(from_date.year, 12, 31).date(),
    #         },
    #     ]

    #     # Initialize lists to store the dates for each quarter
    #     date_lists = []
    #     date_details_list = []  # List to store detailed quarter-wise information
    #     all_dates = []

    #     # Loop through each quarter in the range
    #     for items in self.item_target_table:
    #         for quarter in quarters:
    #             current_start_date = quarter["start"]
    #             current_end_date = min(quarter["end"], to_date)

    #             # Create the list for the current quarter
    #             quarter_list = []
    #             for day in total_days_list_dates:
    #                 if current_start_date <= day <= current_end_date:
    #                     quarter_list.append(day.strftime("%Y-%m-%d"))
    #                     all_dates.append(day.strftime("%Y-%m-%d"))

    #             quarter_list_length = len(quarter_list)
    #             item_value = quarter_list_length * items.quantity

    #             # Add the quarter list to date_lists
    #             date_lists.append(quarter_list)

    #             # Add to date_details_list
    #             date_details_list.append(
    #                 {
    #                     "quarter": quarter["quarter"],
    #                     "quarter_start_date": quarter_list[0] if quarter_list else None,
    #                     "quarter_end_date": quarter_list[-1] if quarter_list else None,
    #                     "dates": quarter_list,
    #                     "item_value": item_value,
    #                     "itemGroup": items.item_group,
    #                     "uom": items.uom,
    #                 }
    #             )

    #     # Return both the merged list and the detailed list
    #     return date_details_list

    # def generate_yearly_data_item(self):
    #     # Get the list of total days excluding holidays and optionally Sundays
    #     total_days_list = self.get_total_days_list()

    #     # Convert total_days_list to date objects for processing
    #     total_days_list_dates = [
    #         datetime.strptime(date_str, "%Y-%m-%d").date()
    #         for date_str in total_days_list
    #     ]

    #     if not total_days_list_dates:
    #         raise ValueError(
    #             "No valid dates available in the range after applying filters."
    #         )

    #     to_date = total_days_list_dates[-1]
    #     from_date = total_days_list_dates[0]

    #     # Initialize list to store detailed year-wise information
    #     date_details_list = []
    #     all_dates = []

    #     # Loop through each item in item_target_table
    #     for items in self.item_target_table:
    #         current_year = from_date.year  # Reset the year for each item group

    #         # Loop through each year in the range for the current item
    #         while current_year <= to_date.year:
    #             # Set the start and end date for the current year
    #             year_start_date = datetime(current_year, 1, 1).date()
    #             year_end_date = datetime(current_year, 12, 31).date()
    #             # Use to_date if it's within the year
    #             current_end_date = min(year_end_date, to_date)

    #             # Create the list for the current year
    #             year_list = [
    #                 day.strftime("%Y-%m-%d")
    #                 for day in total_days_list_dates
    #                 if year_start_date <= day <= current_end_date
    #             ]
    #             all_dates.extend(year_list)

    #             year_list_length = len(year_list)
    #             item_value = year_list_length * items.quantity

    #             # Add to date_details_list
    #             date_details_list.append(
    #                 {
    #                     "year_start_date": year_start_date.strftime("%Y-%m-%d"),
    #                     "year_end_date": year_end_date.strftime("%Y-%m-%d"),
    #                     "dates": year_list,
    #                     "item_value": item_value,  
    #                     "itemGroup": items.item_group,
    #                     "uom": items.uom,
    #                 }
    #             )

    #             # Move to the next year
    #             current_year += 1

    #     # Return the detailed list
    #     return date_details_list
    def validate(self):
        first_day_of_the_week = frappe.get_system_settings("first_day_of_the_week")
        print("\n\n\n\n\n", self.get_weeks_between_dates(first_day_of_the_week))
    def get_total_days_list(self):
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
    def get_weeks_between_dates(self, first_day_of_the_week):
        total_days = self.get_total_days_list()
        from_date = datetime.strptime(str(self.from_date), "%Y-%m-%d")
        to_date = datetime.strptime(str(self.to_date), "%Y-%m-%d")

        week_start_day = first_day_of_the_week.lower().capitalize()
        days_of_week = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]

        if week_start_day not in days_of_week:
            raise ValueError(f"Invalid start day of the week: {week_start_day}")

        start_day_index = days_of_week.index(week_start_day)

        # Adjust the from_date to match the first day of the week
        while from_date.weekday() != start_day_index:
            from_date -= timedelta(days=1)

        weeks_list = []
        current_start = from_date

        while current_start <= to_date:
            current_end = current_start + timedelta(days=6)

            if current_end > to_date:
                current_end = to_date

            # Get the dates for the current week
            week_dates = [
                (current_start + timedelta(days=i)).strftime("%Y-%m-%d")
                for i in range((current_end - current_start).days + 1)
            ]

            # Filter week_dates based on total_days
            filtered_week_dates = [date for date in week_dates if date in total_days]

            # Only append if there are valid dates in this week
            if filtered_week_dates:
                weeks_list.append(
                    {
                        "weekStart": filtered_week_dates[0],
                        "weekEnd": filtered_week_dates[-1],
                        "dates": filtered_week_dates,
                        "lead_target": self.lead_target * len(filtered_week_dates),
                    }
                )

            current_start = current_end + timedelta(days=1)
        return weeks_list