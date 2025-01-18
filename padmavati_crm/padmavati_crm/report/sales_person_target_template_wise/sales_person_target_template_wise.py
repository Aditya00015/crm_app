# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe
import calendar
from datetime import datetime, timedelta

# Static Month Mapping
month_mapping = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}
month_names = [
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


def execute(filters=None):
    columns = get_columns(filters)
    data = getData(
        filters.months,
        filters.years,
        filters.sales_person,
        filters.from_date,
        filters.to_date,
    )
    return columns, data


def get_columns(filters):
    columns = [
        {
            "fieldname": "sales_person",
            "label": ("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 240,
        },
        {
            "fieldname": "employee_id",
            "label": ("Employee"),
            "fieldtype": "link",
            "options": "Employee",
            "width": 200,
        },
        {
            "fieldname": "designation",
            "label": ("Designation"),
            "fieldtype": "link",
            "options": "Designation",
            "width": 160,
        },
        {
            "fieldname": "item_group",
            "label": ("Item Group"),
            "fieldtype": "link",
            "options": "Item Group",
            "width": 160,
        },
    ]
    if filters.months != "Custom":
        [columns.append(days) for days in calculateDays(filters.months, filters.years)]
        return columns
    else:
        [
            columns.append(days)
            for days in calculateDaysBasedOnDateRange(
                filters.months, filters.from_date, filters.to_date
            )
        ]
        return columns


def calculateDays(month, year):
    if month != "Custom":
        month_num = month_mapping.get(month.capitalize())
        if not month_num:
            raise ValueError("Invalid month name provided")
        num_days = calendar.monthrange(int(year), int(month_num))[1]
        days_in_month = [
            {
                "fieldname": f"day{day}",
                "label": f"{day}",
                "fieldtype": "Data",
                "width": 200,
            }
            for day in range(1, num_days + 1)
        ]
        return days_in_month


def calculateDaysBasedOnDateRange(month, from_date, to_date):
    if month == "Custom":
        from_date = datetime.strptime(from_date, "%Y-%m-%d")
        to_date = datetime.strptime(to_date, "%Y-%m-%d")
        days_in_range = []
        current_date = from_date
        while current_date <= to_date:
            day = current_date.day
            month_name = month_names[current_date.month - 1]
            days_in_range.append(
                {
                    "fieldname": f"day{day}{month_name}",
                    "label": f"{day} {month_name[:3]}",
                    "fieldtype": "Data",
                    "width": 200,
                }
            )
            current_date += timedelta(days=1)
        return days_in_range


def getData(month, year, salesPerson=None, from_date=None, to_date=None):
    flattened_data = []
    doc = frappe.get_doc("Target Settings")
    child_table_data = doc.get("designations")
    isTemplateBasedDesignations = [row.designation for row in child_table_data]

    salesPersons = frappe.get_list(
        "Sales Person",
        filters={
            "custom_employee_designation": ["in", isTemplateBasedDesignations],
            "enabled": 1,
            **({"name": salesPerson} if salesPerson else {}),
        },
        fields=["*"],
    )

    if month != "Custom":
        month_num = month_mapping.get(month.capitalize())
        if not month_num:
            raise ValueError("Invalid month provided")
        num_days = calendar.monthrange(int(year), int(month_num))[1]
        days_in_month = [f"day{day}" for day in range(1, num_days + 1)]

        for salesPerson in salesPersons:
            itemGroups = []
            salesPersonRecord = frappe.get_doc("Sales Person", salesPerson.get("name"))
            employee = frappe.get_doc("Employee", salesPerson.get("employee"))
            holiday_list = employee.get("holiday_list")
            target_template = employee.get("custom_target_template") or None
            holidays = frappe.get_doc("Holiday List", holiday_list).get("holidays")
            sundayDates = [
                dates.holiday_date for dates in holidays if dates.get("weekly_off") == 1
            ]
            holidayDates = [
                dates.holiday_date for dates in holidays if dates.get("weekly_off") == 0
            ]
            itemGroupsMargin = []

            if target_template:
                itemGroupsMargin = [
                    {"itemGroup": items.get("item_group"), "margin": items.margin}
                    for items in frappe.get_doc(
                        "Target Breakdown", target_template
                    ).get("itemgroups")
                ]
                target_breakdown = frappe.get_doc("Target Breakdown", target_template)
                salesPersonIncludeSundays = target_breakdown.get(
                    "include_sundays", False
                )
                salesPersonIncludeHolidays = target_breakdown.get(
                    "include_holidays", False
                )
            else:
                salesPersonIncludeSundays = False
                salesPersonIncludeHolidays = False

            parent_row = {
                "indent": 0,
                "sales_person": salesPerson.get("name"),
                "employee_id": salesPerson.get("employee"),
                "designation": salesPerson.get("custom_employee_designation"),
                "parent_row": salesPerson.get("name"),
                "item_group": None,
            }
            parent_row.update({day: 0 for day in days_in_month})

            for day in range(1, num_days + 1):
                current_date = datetime.strptime(
                    f"{year}-{month_num:02d}-{day:02d}", "%Y-%m-%d"
                ).date()
                aggregated_target = 0
                achieved_target = 0

                for data in salesPersonRecord.get(
                    "custom_daily_item_group_details", []
                ):
                    item_date = data.get("date")
                    item_to = data.get("to_date")
                    target = data.get("target", 0)

                    if item_date and item_to and item_date <= current_date <= item_to:
                        aggregated_target += target
                        itemGroups.append(data.get("item_group"))

                uniqueItemGroups = list(set(itemGroups))
                for item_group in uniqueItemGroups:
                    result = frappe.db.sql(
                        """
                        SELECT SUM(soi.qty)
                        FROM `tabSales Order Item` soi
                        JOIN `tabSales Order` so
                        ON soi.parent = so.name
                        WHERE so.custom_sales_person = %s
                        AND soi.item_group = %s
                        AND so.transaction_date = %s
                        AND so.docstatus = 1
                        """,
                        (
                            salesPerson.get("name"),
                            item_group,
                            current_date,
                        ),
                    )
                    achieved_target += result[0][0] if result and result[0][0] else 0

                if not salesPersonIncludeHolidays and not salesPersonIncludeSundays:
                    if current_date in sundayDates:
                        parent_row[f"day{day}"] = f"<p style='color : #baba29'>WO</p>"
                    elif current_date in holidayDates:
                        parent_row[f"day{day}"] = f"<p style='color : blue'>HO</p>"
                    else:
                        parent_row[f"day{day}"] = (
                            f"<p style='width : 100%; text-align : center'>{achieved_target}/{aggregated_target}</p>"
                        )
                elif not salesPersonIncludeHolidays and salesPersonIncludeSundays:
                    if current_date in holidayDates:
                        parent_row[f"day{day}"] = f"<p style='color : blue'>HO</p>"
                    else:
                        parent_row[f"day{day}"] = (
                            f"<p style='width : 100%; text-align : center'>{achieved_target}/{aggregated_target}</p>"
                        )
                elif salesPersonIncludeHolidays and not salesPersonIncludeSundays:
                    if current_date in sundayDates:
                        parent_row[f"day{day}"] = f"<p style='color : #baba29'>WO</p>"
                    else:
                        parent_row[f"day{day}"] = (
                            f"<p style='width : 100%; text-align : center'>{achieved_target}/{aggregated_target}</p>"
                        )
                elif salesPersonIncludeHolidays and salesPersonIncludeSundays:
                    parent_row[f"day{day}"] = (
                        f"<p style='width : 100%; text-align : center'>{achieved_target}/{aggregated_target}</p>"
                    )
            flattened_data.append(parent_row)
            for data in salesPersonRecord.get("custom_daily_item_group_details", []):
                item_date = data.get("date")
                item_to = data.get("to_date")
                if item_date and item_to and item_date <= current_date <= item_to:
                    child_row = {
                        "indent": 1,
                        "sales_person": salesPerson.get("name"),
                        "employee_id": salesPerson.get("employee"),
                        "designation": salesPerson.get("custom_employee_designation"),
                        "item_group": data.get("item_group"),
                    }
                    child_row.update({day: 0 for day in days_in_month})
                    for day in range(1, num_days + 1):
                        current_date = datetime.strptime(
                            f"{year}-{month_num:02d}-{day:02d}", "%Y-%m-%d"
                        ).date()
                        if item_date <= current_date <= item_to:
                            acheivedTarget = frappe.db.sql(
                                """
                                SELECT SUM(soi.qty)
                                FROM `tabSales Order Item` soi
                                JOIN `tabSales Order` so
                                ON soi.parent = so.name
                                WHERE so.custom_sales_person = %s
                                AND soi.item_group = %s
                                AND so.transaction_date = %s
                                AND so.docstatus = 1
                                """,
                                (
                                    salesPerson.get("name"),
                                    data.get("item_group"),
                                    current_date,
                                ),
                            )
                            acheivedTarget = (
                                acheivedTarget[0][0]
                                if acheivedTarget and acheivedTarget[0][0]
                                else 0
                            )
                            target = data.get("target", 0)
                            if len(itemGroupsMargin) > 0:
                                matched_items = [
                                    x
                                    for x in itemGroupsMargin
                                    if x.get("itemGroup") == data.get("item_group")
                                ]
                                acheivedSalary = acheivedTarget * matched_items[0].get(
                                    "margin", 0
                                )
                                if (
                                    not salesPersonIncludeHolidays
                                    and not salesPersonIncludeSundays
                                ):
                                    if current_date in sundayDates:
                                        child_row[f"day{day}"] = (
                                            f"<p style='color : #baba29'>WO</p>"
                                        )
                                    elif current_date in holidayDates:
                                        child_row[f"day{day}"] = (
                                            f"<p style='color : blue'>HO</p>"
                                        )
                                    else:
                                        child_row[f"day{day}"] = (
                                            f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                        )
                                elif (
                                    not salesPersonIncludeHolidays
                                    and salesPersonIncludeSundays
                                ):
                                    if current_date in holidayDates:
                                        child_row[f"day{day}"] = (
                                            f"<p style='color : blue'>HO</p>"
                                        )
                                    else:
                                        child_row[f"day{day}"] = (
                                            f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                        )
                                elif (
                                    salesPersonIncludeHolidays
                                    and not salesPersonIncludeSundays
                                ):
                                    if current_date in sundayDates:
                                        child_row[f"day{day}"] = (
                                            f"<p style='color : #baba29'>WO</p>"
                                        )
                                    else:
                                        child_row[f"day{day}"] = (
                                            f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                        )
                                elif (
                                    salesPersonIncludeHolidays
                                    and salesPersonIncludeSundays
                                ):
                                    child_row[f"day{day}"] = (
                                        f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                    )
                    flattened_data.append(child_row)
            total_row = {
                "indent": 1,
                "sales_person": salesPerson.get("name"),
                "employee_id": salesPerson.get("employee"),
                "designation": salesPerson.get("custom_employee_designation"),
                "item_group": "Total",
            }
            total_acheived_salary = 0
            for day in range(1, num_days + 1):
                current_date = datetime.strptime(
                    f"{year}-{month_num:02d}-{day:02d}", "%Y-%m-%d"
                ).date()
                total_day_salary = 0
                for data in salesPersonRecord.get(
                    "custom_daily_item_group_details", []
                ):
                    item_date = data.get("date")
                    item_to = data.get("to_date")
                    if item_date and item_to and item_date <= current_date <= item_to:
                        acheivedTarget = frappe.db.sql(
                            """
                            SELECT SUM(soi.qty)
                            FROM `tabSales Order Item` soi
                            JOIN `tabSales Order` so
                            ON soi.parent = so.name
                            WHERE so.custom_sales_person = %s
                            AND soi.item_group = %s
                            AND so.transaction_date = %s
                            AND so.docstatus = 1
                            """,
                            (
                                salesPerson.get("name"),
                                data.get("item_group"),
                                current_date,
                            ),
                        )
                        acheivedTarget = (
                            acheivedTarget[0][0]
                            if acheivedTarget and acheivedTarget[0][0]
                            else 0
                        )
                        if len(itemGroupsMargin) > 0:
                            matched_items = [
                                x
                                for x in itemGroupsMargin
                                if x.get("itemGroup") == data.get("item_group")
                            ]
                            acheivedSalary = acheivedTarget * matched_items[0].get(
                                "margin", 0
                            )
                            total_day_salary += acheivedSalary
                total_acheived_salary += total_day_salary
                total_row[f"day{day}"] = f"Rs {total_day_salary}"
            total_row["total_acheived_salary"] = f"Rs {total_acheived_salary}"
            flattened_data.append(total_row)
        return flattened_data
    elif month == "Custom" and from_date is not None and to_date is not None:
        from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
        to_date = datetime.strptime(to_date, "%Y-%m-%d").date()
        date_list = []
        current_date = from_date
        while current_date <= to_date:
            date_list.append(current_date)
            current_date += timedelta(days=1)
        for salesPerson in salesPersons:
            salesPersonRecord = frappe.get_doc("Sales Person", salesPerson.get("name"))
            employee = frappe.get_doc("Employee", salesPerson.get("employee"))
            holiday_list = employee.get("holiday_list")
            target_template = employee.get("custom_target_template")
            holidays = frappe.get_doc("Holiday List", holiday_list).get("holidays")
            sundayDates = [
                dates.holiday_date for dates in holidays if dates.weekly_off == 1
            ]
            holidayDates = [
                dates.holiday_date for dates in holidays if dates.weekly_off == 0
            ]
            itemGroupsMargin = []
            if target_template:
                [
                    itemGroupsMargin.append(
                        {"itemGroup": items.get("item_group"), "margin": items.margin}
                    )
                    for items in frappe.get_doc(
                        "Target Breakdown", employee.get("custom_target_template")
                    ).get("itemgroups")
                ]
                target_breakdown = frappe.get_doc("Target Breakdown", target_template)
                salesPersonIncludeSundays = target_breakdown.get("include_sundays")
                salesPersonIncludeHolidays = target_breakdown.get("include_holidays")
            else:
                salesPersonIncludeSundays = False
                salesPersonIncludeHolidays = False
                itemGroupsMargin = []
            parent_row = {
                "indent": 0,
                "sales_person": salesPerson.get("name"),
                "employee_id": salesPerson.get("employee"),
                "designation": salesPerson.get("custom_employee_designation"),
                "parent_row": salesPerson.get("name"),
                "item_group": None,
            }
            parent_row.update(
                {f"day{date.day}{month_names[date.month - 1]}": 0 for date in date_list}
            )
            for current_date in date_list:
                aggregated_target = 0
                achieved_target = 0
                itemGroups = []
                for data in salesPersonRecord.get(
                    "custom_daily_item_group_details", []
                ):
                    item_date = data.get("date")
                    item_to = data.get("to_date")
                    target = data.get("target", 0)
                    if item_date and item_to and item_date <= current_date <= item_to:
                        aggregated_target += target
                        itemGroups.append(data.get("item_group"))
                    uniqueItemGroups = list(set(itemGroups))
                    for item_group in uniqueItemGroups:
                        result = frappe.db.sql(
                            """
                            SELECT SUM(soi.qty)
                            FROM `tabSales Order Item` soi
                            JOIN `tabSales Order` so
                            ON soi.parent = so.name
                            WHERE so.custom_sales_person = %s
                            AND soi.item_group = %s
                            AND so.transaction_date = %s
                            AND so.docstatus = 1
                            """,
                            (
                                salesPerson.get("name"),
                                item_group,
                                current_date,
                            ),
                        )
                        achieved_target += (
                            result[0][0] if result and result[0][0] else 0
                        )
                    fieldname = (
                        f"day{current_date.day}{month_names[current_date.month - 1]}"
                    )
                    if item_date and item_to and item_date <= current_date <= item_to:
                        if (
                            not salesPersonIncludeHolidays
                            and not salesPersonIncludeSundays
                        ):
                            if current_date in sundayDates:
                                parent_row[fieldname] = (
                                    f"<p style='color : #baba29'>WO</p>"
                                )
                            elif current_date in holidayDates:
                                parent_row[fieldname] = (
                                    f"<p style='color : blue'>HO</p>"
                                )
                            else:
                                parent_row[fieldname] = (
                                    f"{achieved_target}/{aggregated_target}"
                                )
                        elif (
                            not salesPersonIncludeHolidays and salesPersonIncludeSundays
                        ):
                            if current_date in holidayDates:
                                parent_row[fieldname] = (
                                    f"<p style='color : blue'>HO</p>"
                                )
                            else:
                                parent_row[fieldname] = (
                                    f"{achieved_target}/{aggregated_target}"
                                )
                        elif (
                            salesPersonIncludeHolidays and not salesPersonIncludeSundays
                        ):
                            if current_date in sundayDates:
                                parent_row[fieldname] = (
                                    f"<p style='color : #baba29'>WO</p>"
                                )
                            else:
                                parent_row[fieldname] = (
                                    f"{achieved_target}/{aggregated_target}"
                                )
                        elif salesPersonIncludeHolidays and salesPersonIncludeSundays:
                            parent_row[fieldname] = (
                                f"{achieved_target}/{aggregated_target}"
                            )
            child_rows = []
            for data in salesPersonRecord.get("custom_daily_item_group_details", []):
                item_date = data.get("date")
                item_to = data.get("to_date")
                target = data.get("target", 0)
                item_group = data.get("item_group")
                child_row = {
                    "indent": 1,
                    "sales_person": None,
                    "employee_id": None,
                    "designation": None,
                    "item_group": item_group,
                }
                if item_date and item_to and item_date <= current_date <= item_to:
                    child_row.update(
                        {
                            f"day{date.day}{month_names[date.month - 1]}": 0
                            for date in date_list
                        }
                    )
                    for current_date in date_list:
                        fieldname = f"day{current_date.day}{month_names[current_date.month - 1]}"
                        if item_date <= current_date <= item_to:
                            acheivedTarget = frappe.db.sql(
                                """
                                    SELECT SUM(soi.qty)
                                    FROM `tabSales Order Item` soi
                                    JOIN `tabSales Order` so
                                    ON soi.parent = so.name
                                    WHERE so.custom_sales_person = %s
                                    AND soi.item_group = %s
                                    AND so.transaction_date = %s
                                    AND so.docstatus = 1
                                    """,
                                (
                                    salesPerson.get("name"),
                                    data.get("item_group"),
                                    current_date,
                                ),
                            )
                            acheivedTarget = (
                                acheivedTarget[0][0]
                                if acheivedTarget and acheivedTarget[0][0]
                                else 0
                            )
                            target = data.get("target", 0)
                            if len(itemGroupsMargin) > 0:
                                matched_items = [
                                    x
                                    for x in itemGroupsMargin
                                    if x.get("itemGroup") == data.get("item_group")
                                ]
                                acheivedSalary = acheivedTarget * matched_items[0].get(
                                    "margin", 0
                                )
                                if (
                                    not salesPersonIncludeHolidays
                                    and not salesPersonIncludeSundays
                                ):
                                    if current_date in sundayDates:
                                        child_row[fieldname] = (
                                            f"<p style='color : #baba29'>WO</p>"
                                        )
                                    elif current_date in holidayDates:
                                        child_row[fieldname] = (
                                            f"<p style='color : blue'>HO</p>"
                                        )
                                    else:
                                        child_row[fieldname] = (
                                            f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                        )
                                elif (
                                    not salesPersonIncludeHolidays
                                    and salesPersonIncludeSundays
                                ):
                                    if current_date in holidayDates:
                                        child_row[fieldname] = (
                                            f"<p style='color : blue'>HO</p>"
                                        )
                                    else:
                                        child_row[fieldname] = (
                                            f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                        )
                                elif (
                                    salesPersonIncludeHolidays
                                    and not salesPersonIncludeSundays
                                ):
                                    if current_date in sundayDates:
                                        child_row[fieldname] = (
                                            f"<p style='color : #baba29'>WO</p>"
                                        )
                                    else:
                                        child_row[fieldname] = (
                                            f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                        )
                                elif (
                                    salesPersonIncludeHolidays
                                    and salesPersonIncludeSundays
                                ):
                                    child_row[fieldname] = (
                                        f"<div style ='display : flex !important; justify-content: space-between;'><p style='border-right:1px solid black ; width : 50% !important'>Rs {acheivedSalary}</p><p style='width : 50% !important'>{acheivedTarget}/{target}</p></div>"
                                    )
                    child_rows.append(child_row)
            flattened_data.append(parent_row)
            flattened_data.extend(child_rows)
        return flattened_data
