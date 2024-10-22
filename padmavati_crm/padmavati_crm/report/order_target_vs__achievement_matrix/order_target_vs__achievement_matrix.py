# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import calendar
from frappe.utils import getdate
import frappe

def execute(filters=None):
    if not filters:
        filters = {}
    
    # Set default month and year if not provided
    filters["month"] = filters.get("month", getdate().month)
    filters["year"] = filters.get("year", getdate().year)

    columns = get_columns(filters)
    data = get_data(filters)

    return columns, data

def get_columns(filters):
    # Convert filters to integers
    filters["month"] = int(filters["month"])
    filters["year"] = int(filters["year"])

    month_days = calendar.monthrange(filters["year"], filters["month"])[1]

    columns = [
        {
            "label": "Sales Person",
            "fieldname": "sales_person_name",
            "fieldtype": "Link",  # Changed to Link
            "options": "Sales Person",  # Specify the doctype
            "width": 150,
        },
        {
            "label": "Employee Full Name",
            "fieldname": "employee_full_name",
            "fieldtype": "Link",  # Changed to Link
            "options": "Employee",  # Specify the doctype
            "width": 200,
        },
        {
            "label": "Designation",
            "fieldname": "designation",
            "fieldtype": "Data",
            "width": 150,
        },
    ]

    for day in range(1, month_days + 1):
        day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
        weekday_name = day_date.strftime("%a")
        columns.append(
            {
                "label": f"{day} {weekday_name}",
                "fieldname": f"day_{day}",
                "fieldtype": "float",
                "width": 80,
            }
        )

    return columns

def get_employee_holidays(employee_id, filters):
    # Fetch the holiday list for the employee
    holiday_list = frappe.db.get_value('Employee', employee_id, 'holiday_list')
    
    if not holiday_list:
        return []

    # Fetch the week_of field from the Holiday List doctype
    week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')
    
    # Fetch holidays from the Holiday child table, month and year specific
    holidays = frappe.db.sql("""
        SELECT holiday_date, description
        FROM `tabHoliday` 
        WHERE parent = %(holiday_list)s 
          AND MONTH(holiday_date) = %(month)s 
          AND YEAR(holiday_date) = %(year)s
    """, {"holiday_list": holiday_list, "month": filters['month'], "year": filters['year']}, as_dict=1)

    # Determine whether it's a "WO" (Week Off) or "HO" (Holiday)
    holiday_results = []
    for holiday in holidays:
        holiday_status = "WO" if holiday['description'] == week_of else "HO"
        holiday_results.append({
            "holiday_date": getdate(holiday['holiday_date']),
            "status": holiday_status
        })
    
    return holiday_results

def get_data(filters):
    query = """
        SELECT 
            sp.name AS sales_person_name, 
            emp.name AS employee_id, 
            emp.employee_name AS employee_full_name,
            emp.designation AS designation,
            digt.target AS daily_lead_target,
            DAY(so.creation) AS day, 
            digt.date AS from_date,
            digt.item_group AS item_group,
            digt.to_date AS to_date,
            COUNT(DISTINCT so.name) AS lead_count  -- Count distinct leads to avoid duplicates
        FROM `tabSales Person` sp
        JOIN `tabEmployee` emp ON sp.employee = emp.name
        LEFT JOIN `tabSales Order` so ON so.custom_sales_person = sp.name
        LEFT JOIN `tabSales Order Item` soitem ON soitem.parent = so.name  -- Join Sales Order Item
        LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name
        WHERE MONTH(so.creation) = %(month)s AND YEAR(so.creation) = %(year)s
    """

    conditions = []
    if filters.get("sales_person"):
        conditions.append("sp.name = %(sales_person)s")

    if filters.get("company"):
        conditions.append("so.company = %(company)s")

    if conditions:
        query += " AND " + " AND ".join(conditions)

    query += " GROUP BY sp.name, DAY(so.creation)"

    lead_data = frappe.db.sql(query, filters, as_dict=1)

    sales_person_data = {}

    for row in lead_data:
        if row["sales_person_name"] not in sales_person_data:
            sales_person_data[row["sales_person_name"]] = {
                "sales_person_name": row["sales_person_name"],
                "employee_full_name": row["employee_full_name"],
                "designation": row["designation"],
                "daily_lead_target": row["daily_lead_target"],
                "from_date": row["from_date"],
                "to_date": row["to_date"],
                "day_leads": {},
                "holidays": get_employee_holidays(row["employee_id"], filters)  # Fetch holidays here
            }

        day_key = f"day_{row['day']}"
        sales_person_data[row["sales_person_name"]]["day_leads"][day_key] = row["lead_count"]

    final_data = []
    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_full_name": data["employee_full_name"],
            "designation": data["designation"],
        }

        for day in range(1, calendar.monthrange(filters["year"], filters["month"])[1] + 1):
            day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
            day_key = f"day_{day}"
            lead_count = data["day_leads"].get(day_key, 0)
            daily_target = data["daily_lead_target"]
            from_date = data["from_date"]
            to_date = data["to_date"]

            # Check for holiday status
            holiday_status = next((h['status'] for h in data["holidays"] if h["holiday_date"] == day_date), None)

            if holiday_status == "WO":
                row_data[day_key] = '<span style="color: orange;">WO</span>'
            elif holiday_status == "HO":
                row_data[day_key] = '<span style="color: blue;">HO</span>'
            else:
                if from_date and to_date and from_date <= day_date <= to_date:
                    if lead_count >= daily_target:
                        row_data[day_key] = f'<span style="color: green;">{lead_count}/{daily_target}</span>'
                    else:
                        row_data[day_key] = f'<span style="color: red;">{lead_count}/{daily_target}</span>'
                else:
                    row_data[day_key] = "N/A"

        final_data.append(row_data)

    return final_data
