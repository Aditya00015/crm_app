# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import today
from datetime import datetime, timedelta
import calendar

months = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


class TargetBreakdown(Document):
    def before_naming(self):
        code = ""
        if self.territory:
            code += frappe.db.get_value(
                "Territory", {"name": self.territory}, "custom_unique_code"
            )
        self.unique_code = code

    def validate(self):
        final_result = []
        allowance = self.allowance
        salaryPerMonth = 0
        current_year = datetime.strptime(today(), "%Y-%m-%d").year
        current_month_name = calendar.month_name[
            datetime.strptime(today(), "%Y-%m-%d").month
        ]
        monthsToShow = months[months.index(current_month_name) :]
        for targetDets in self.itemgroups:
            salaryPerMonth += targetDets.salary_per_month
        holidayDatesData = getHolidaysWithData(
            self.include_sundays,
            self.include_holidays,
            self.holiday_list,
            monthsToShow,
            current_year,
            allowance,
            self.per_month_salary,
            self.monthly_lead_target,
            self.monthly_revisit_target,
            self.monthly_target_amount
        )
        for targetDets in self.itemgroups:
            salaryPerMonth += targetDets.salary_per_month
        for month in monthsToShow:
            match = next(
                (item for item in holidayDatesData if item["month"] == month), {}
            )
            final_result.append({"month": month, **match})
        if self.overview:
            self.overview = []
            for data in final_result:
                self.append("overview", data)
            # total_working_days = sum(item["working_days"] for item in final_result)
            # total_aggregated_allowance = sum(
            #     item["total_allowance"] for item in final_result
            # )
            # total_aggregated_salary = sum(item["salary"] for item in final_result)
            # this_month_lead_target = sum(
            #     item["this_month_lead_target"] for item in final_result
            # )
            # this_month_revisit_target = sum(
            #     item["this_month_revisit_target"] for item in final_result
            # )
            # this_month_amount_target = sum(
            #     item["this_month_amount_target"] for item in final_result
            # )
            # self.append(
            #     "overview",
            #     {
            #         "month": "<b>Total</b>",
            #         "working_days": total_working_days,
            #         "total_allowance": total_aggregated_allowance,
            #         "salary": total_aggregated_salary,
            #         "this_month_lead_target": this_month_lead_target,
            #         "this_month_revisit_target": this_month_revisit_target,
            #         "this_month_amount_target": this_month_amount_target,
            #     },
            # )
        else:
            for data in final_result:
                self.append("overview", data)
            # total_working_days = sum(item["working_days"] for item in final_result)
            # total_aggregated_allowance = sum(
            #     item["total_allowance"] for item in final_result
            # )
            # total_aggregated_salary = sum(item["salary"] for item in final_result)
            # this_month_lead_target = sum(
            #     item["this_month_lead_target"] for item in final_result
            # )
            # this_month_revisit_target = sum(
            #     item["this_month_revisit_target"] for item in final_result
            # )
            # this_month_amount_target = sum(
            #     item["this_month_amount_target"] for item in final_result
            # )
            # self.append(
            #     "overview",
            #     {
            #         "month": "<b>Total</b>",
            #         "working_days": total_working_days,
            #         "total_allowance": total_aggregated_allowance,
            #         "salary": total_aggregated_salary,
            #         "this_month_lead_target": this_month_lead_target,
            #         "this_month_revisit_target": this_month_revisit_target,
            #         "this_month_amount_target": this_month_amount_target,
            #     },
            # )


def getHolidaysWithData(
    includeSundays,
    includeHolidays,
    holidayList,
    monthsToShow,
    current_year,
    allowance,
    salaryPerMonth,
    dailyLead,
    dailyRevisit,
    monthlyTargetAmount
):
    
    holidayRecord = frappe.get_doc("Holiday List", holidayList).get("holidays")
    monthData = []
    currentYear = datetime.now().strftime("%Y")
    for month_name in monthsToShow:
        month_index = months.index(month_name) + 1
        first_date = datetime(current_year, month_index, 1).date()
        last_date = datetime(
            current_year,
            month_index,
            calendar.monthrange(current_year, month_index)[1],
        ).date()

        working_days = (last_date - first_date).days + 1

        if includeHolidays and includeSundays:
            pass
        elif not includeHolidays and includeSundays:
            for dates in holidayRecord:
                holiday_date = dates.get("holiday_date")
                if (
                    first_date <= holiday_date <= last_date
                    and dates.get("weekly_off") == 0
                ):
                    working_days -= 1
        elif includeHolidays and not includeSundays:
            for dates in holidayRecord:
                holiday_date = dates.get("holiday_date")
                if (
                    first_date <= holiday_date <= last_date
                    and dates.get("weekly_off") == 1
                ):
                    working_days -= 1
        else:
            for dates in holidayRecord:
                holiday_date = dates.get("holiday_date")
                if first_date <= holiday_date <= last_date:
                    working_days -= 1
        monthData.append(
            {
                "month": month_name,
                "working_days": working_days,
                "total_allowance": allowance * working_days,
                "salary": salaryPerMonth + (allowance * working_days),
                "this_month_lead_target": dailyLead * working_days,
                "this_month_revisit_target": dailyRevisit * working_days,
                "this_month_amount_target": round(monthlyTargetAmount / working_days, 2) if monthlyTargetAmount else None,
                "year": currentYear
            }
        )

    return monthData


def getWorkingDays(holidayList, includeSundays, includeHolidays):
    """
    Get working days based on holiday list and inclusion of Sundays and holidays.
    """
    holidayRecord = frappe.get_doc("Holiday List", holidayList).get("holidays")
    currentYear = datetime.now().strftime("%Y")
    currentMonth = datetime.now().strftime("%B")
    first_date = datetime.strptime(f"{currentYear} {currentMonth} 1", "%Y %B %d").date()
    last_date = datetime.strptime(
        f"{currentYear} {currentMonth} {calendar.monthrange(int(currentYear), months.index(currentMonth) + 1)[1]}",
        "%Y %B %d",
    ).date()
    working_days = (last_date - first_date).days + 1

    if includeHolidays and includeSundays:
            pass
    elif not includeHolidays and includeSundays:
        for dates in holidayRecord:
            holiday_date = dates.get("holiday_date")
            if (
                first_date <= holiday_date <= last_date
                and dates.get("weekly_off") == 0
            ):
                working_days -= 1
    elif includeHolidays and not includeSundays:
        for dates in holidayRecord:
            holiday_date = dates.get("holiday_date")
            if (
                first_date <= holiday_date <= last_date
                and dates.get("weekly_off") == 1
            ):
                working_days -= 1
    else:
        for dates in holidayRecord:
            holiday_date = dates.get("holiday_date")
            if first_date <= holiday_date <= last_date:
                working_days -= 1
    return working_days

def workingDaysInMonth(year, month, includeSundays, includeHolidays, holidayList):
    """
    Get working days in a specific month and year based on holiday list and inclusion of Sundays and holidays.
    """
    first_date = datetime.strptime(f"{year} {month} 1", "%Y %B %d").date()
    last_date = datetime.strptime(
        f"{year} {month} {calendar.monthrange(int(year), months.index(month) + 1)[1]}",
        "%Y %B %d",
    ).date()
    working_days = (last_date - first_date).days + 1

    if includeHolidays and includeSundays:
        pass
    elif not includeHolidays and includeSundays:
        for dates in frappe.get_doc("Holiday List", holidayList).get("holidays"):
            holiday_date = dates.get("holiday_date")
            if (
                first_date <= holiday_date <= last_date
                and dates.get("weekly_off") == 0
            ):
                working_days -= 1
    elif includeHolidays and not includeSundays:
        for dates in frappe.get_doc("Holiday List", holidayList).get("holidays"):
            holiday_date = dates.get("holiday_date")
            if (
                first_date <= holiday_date <= last_date
                and dates.get("weekly_off") == 1
            ):
                working_days -= 1
    else:
        for dates in frappe.get_doc("Holiday List", holidayList).get("holidays"):
            holiday_date = dates.get("holiday_date")
            if first_date <= holiday_date <= last_date:
                working_days -= 1

    return working_days