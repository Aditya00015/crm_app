import calendar
from frappe.utils import getdate
import frappe
from datetime import timedelta, date


def execute(filters=None):
    if not filters:
        filters = {}

    filters["month"] = filters.get("month", getdate().month)
    filters["year"] = filters.get("year", getdate().year)

    print("Filters after assignment:", filters)

    columns = get_columns(filters)
    data = get_data(filters)

    return columns, data


def get_columns(filters):
    # Convert filters to integers
    filters["month"] = int(filters["month"])
    filters["year"] = int(filters["year"])

    # Calculate number of weeks in the month
    month_days = calendar.monthrange(filters["year"], filters["month"])[1]
    start_date = date(filters["year"], filters["month"], 1)
    week_ranges = get_week_ranges(start_date, month_days)

    columns = [
        {
            "label": "Sales Person",
            "fieldname": "sales_person_name",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 150,
        },
        {
            "label": "Employee Full Name",
            "fieldname": "employee_full_name",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 200,
        },
        {
            "label": "Designation",
            "fieldname": "designation",
            "fieldtype": "Data",
            "width": 150,
        },
    ]

    # Add week columns
    for i, (start, end) in enumerate(week_ranges, start=1):
        columns.append(
            {
                "label": f"Week {i} ({start.strftime('%d %b')} - {end.strftime('%d %b')})",
                "fieldname": f"week_{i}",
                "fieldtype": "Float",
                "width": 100,
            }
        )

    columns.append(
        {
            "label": "Month Total",
            "fieldname": "month_total",
            "fieldtype": "Float",
            "width": 100,
        }
    )

    return columns


def get_week_ranges(start_date, month_days):
    # Get the list of week start and end dates within the month
    week_ranges = []
    current_date = start_date

    while current_date.month == start_date.month:
        week_start = current_date
        week_end = current_date + timedelta(days=6)
        if week_end.month != start_date.month:
            week_end = date(start_date.year, start_date.month, month_days)
        week_ranges.append((week_start, week_end))
        current_date = week_end + timedelta(days=1)

    return week_ranges


def get_data(filters):
    sales_person_list = []

    if filters.get("team_details") == 1:
        sales_person_list = check_parent_sales_person(filters.get("sales_person"))
    elif filters.get("sales_person"):
        sales_person_list.append({"name": filters["sales_person"]})
    else:
        sales_person_list = frappe.get_list("Sales Person", fields=["name"])

    sales_person_data = {
        person["name"]: {
            "sales_person_name": person["name"],
            "day_leads": {},
            "total_lead_count": 0
        }
        for person in sales_person_list
    }

    query = """
        SELECT 
            sp.name AS sales_person_name, 
            emp.name AS employee_id, 
            emp.employee_name AS employee_full_name,
            emp.designation AS designation,
            digt.target AS daily_lead_target,
            DAY(so.creation) AS day, 
            digt.date AS from_date,
            digt.to_date AS to_date,
            SUM(soi.qty) AS lead_count
        FROM `tabSales Person` sp
        LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
        LEFT JOIN `tabSales Order` so 
        ON so.custom_sales_person = sp.name 
        AND MONTH(so.creation) = %(month)s 
        AND YEAR(so.creation) = %(year)s
        LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name
        LEFT JOIN `tabSales Order Item` soi on so.name=soi.parent
        WHERE sp.name IN %(sales_person_list)s
        GROUP BY sp.name, DAY(so.creation)
    """
    
    lead_data = frappe.db.sql(query, {
        "month": filters["month"], 
        "year": filters["year"], 
        "sales_person_list": [sp["name"] for sp in sales_person_list]
    }, as_dict=1)

    week_ranges = get_week_ranges(date(filters["year"], filters["month"], 1), calendar.monthrange(filters["year"], filters["month"])[1])
    holidays = filters.get("holidays", [])
    leaves = filters.get("leaves", [])

    for row in lead_data:
        sales_person = row["sales_person_name"]
        if sales_person not in sales_person_data:
            continue

        # Check if day is not None before formatting
        if row["day"] is not None:
            day_date = getdate(f"{filters['year']}-{filters['month']}-{row['day']:02d}")
            lead_count = row.get("lead_count", 0)
            sales_person_data[sales_person]["total_lead_count"] += lead_count

            for i, (start, end) in enumerate(week_ranges, start=1):
                if start <= day_date <= end:
                    if f"week_{i}" not in sales_person_data[sales_person]:
                        sales_person_data[sales_person][f"week_{i}"] = 0
                    sales_person_data[sales_person][f"week_{i}"] += lead_count
                    break

    final_data = []
    total_counts = {f"week_{i}": 0 for i in range(1, len(week_ranges) + 1)}
    total_counts["month_total"] = 0

    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_full_name": data.get("employee_full_name", ""),
            "designation": data.get("designation", ""),
            "month_total": data.get("total_lead_count", 0),
        }

        for i in range(1, len(week_ranges) + 1):
            row_data[f"week_{i}"] = data.get(f"week_{i}", 0)
            total_counts[f"week_{i}"] += data.get(f"week_{i}", 0)

        total_counts["month_total"] += data.get("total_lead_count", 0)
        final_data.append(row_data)

    total_row = {
        "sales_person_name": "Total",
        "employee_full_name": "",
        "designation": "",
        "month_total": total_counts["month_total"],
    }

    for i in range(1, len(week_ranges) + 1):
        total_row[f"week_{i}"] = total_counts[f"week_{i}"]

    final_data.append(total_row)

    return final_data


def check_parent_sales_person(sales_person_name):
    if not sales_person_name:
        return []

    team_members = []

    def fetch_team_members(parent_name):
        members = frappe.db.sql("""
            SELECT name 
            FROM `tabSales Person` 
            WHERE parent_sales_person = %(parent_name)s
        """, {"parent_name": parent_name}, as_dict=1)

        for member in members:
            team_members.append(member)
            fetch_team_members(member['name'])

    fetch_team_members(sales_person_name)
    team_members.append({"name": sales_person_name})

    return team_members
