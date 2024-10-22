# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

# import frappe
import calendar
from frappe.utils import getdate
from frappe.utils import getdate, add_days

import frappe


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
            "fieldname": "sales_person_name",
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


def get_data(filters):
    query = """
        SELECT 
            sp.name AS sales_person_name, 
            emp.name AS employee_id, 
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
        AND soitem.item_group = digt.item_group  -- Compare Sales Order Item group with digt.item_group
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
                "daily_lead_target": row["daily_lead_target"],
                "from_date": row["from_date"],
                "to_date": row["to_date"],
                "day_leads": {},
            }

        day_key = f"day_{row['day']}"
        sales_person_data[row["sales_person_name"]]["day_leads"][day_key] = row[
            "lead_count"
        ]

    final_data = []
    for person, data in sales_person_data.items():
        row_data = {"sales_person_name": person}

        for day in range(
            1, calendar.monthrange(filters["year"], filters["month"])[1] + 1
        ):
            day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
            day_key = f"day_{day}"
            lead_count = data["day_leads"].get(day_key, 0)
            daily_target = data["daily_lead_target"]
            from_date = data["from_date"]
            to_date = data["to_date"]

            if from_date and to_date and from_date <= day_date <= to_date:
                if lead_count >= daily_target:
                    row_data[day_key] = (
                        f'<span style="color: green;">{lead_count}/{daily_target}</span>'
                    )
                else:
                    row_data[day_key] = (
                        f'<span style="color: red;">{lead_count}/{daily_target}</span>'
                    )
            else:
                row_data[day_key] = "N/A"

        final_data.append(row_data)
        print("\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",final_data)

    return final_data
