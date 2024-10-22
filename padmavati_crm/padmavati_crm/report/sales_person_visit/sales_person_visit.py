# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
import calendar
from frappe.utils import getdate


def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data


def get_columns(filters):
    if not filters.get("month") or not filters.get("year"):
        filters["month"] = getdate().month
        filters["year"] = getdate().year
    else:
        filters["month"] = int(filters["month"])
        filters["year"] = int(filters["year"])
    month_days = calendar.monthrange(filters["year"], filters["month"])[1]
    columns = [
        {
            "label": "Sales Person",
            "fieldname": "sales_person",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 300,
        },
    ]
    for day in range(1, month_days + 1):
        day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
        weekday_name = day_date.strftime("%a")
        columns.append(
            {
                "label": f"{day} {weekday_name}",
                "fieldname": f"day_{day}",
                "fieldtype": "Int",
                "width": 80,
            }
        )
    return columns

def get_data(filters):
    query = """
        SELECT sp.name AS sales_person, DAY(l.starts_on) AS day, COUNT(l.name) AS visit_count
        FROM `tabSales Person` sp
        JOIN `tabEvent` l ON l.custom_sales_person = sp.name
        WHERE MONTH(l.starts_on) = %(month)s AND YEAR(l.starts_on) = %(year)s AND (l.status) = "Closed"
    """
    
    conditions = []
    if filters.get('sales_person'):
        conditions.append("sp.name = %(sales_person)s")
    
    if conditions:
        query += " AND " + " AND ".join(conditions)
    
    query += " GROUP BY sp.name, DAY(l.creation)"

    lead_data = frappe.db.sql(query, filters, as_dict=1)
    
    sales_person_data = {}
    
    for row in lead_data:
        if row['sales_person'] not in sales_person_data:
            sales_person_data[row['sales_person']] = {"sales_person": row['sales_person']}
        sales_person_data[row['sales_person']][f"day_{row['day']}"] = row['visit_count']
    
    return list(sales_person_data.values())