# Import necessary libraries
import calendar
from frappe.utils import getdate
import frappe
from datetime import timedelta

def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data

def get_columns(filters):
    if not filters.get('month') or not filters.get('year'):
        filters['month'] = getdate().month
        filters['year'] = getdate().year
    else:
        filters['month'] = int(filters['month'])
        filters['year'] = int(filters['year'])

    month_days = calendar.monthrange(filters['year'], filters['month'])[1]
    week_ranges = []
    start_date = getdate(f"{filters['year']}-{filters['month']}-01")
    
    for week_num in range(1, (month_days // 7) + 2):
        end_date = min(start_date + timedelta(days=6), getdate(f"{filters['year']}-{filters['month']}-{month_days}"))
        week_ranges.append((start_date, end_date))
        start_date = end_date + timedelta(days=1)

    columns = [
        {"label": "Sales Person", "fieldname": "sales_person_name", "fieldtype": "Link", "options": "Sales Person", "width": 150},
        {"label": "Employee ID", "fieldname": "employee_id", "fieldtype": "Link", "options": "Employee", "width": 100},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 150},
        {"label": "Designation", "fieldname": "employee_designation", "fieldtype": "Data", "width": 150},
    ]
    
    for i, (start, end) in enumerate(week_ranges, 1):
        columns.append({
            "label": f"Week {i} ({start.strftime('%d %b')} - {end.strftime('%d %b')})",
            "fieldname": f"week_{i}",
            "fieldtype": "float",
            "width": 100
        })

    columns.append({
        "label": "Total Leads of Month",
        "fieldname": "total_leads_of_month",
        "fieldtype": "Int",
        "width": 100
    })
    return columns

def get_data(filters):
    if filters.get("sales_person"):
        sales_person_list = [{"name": filters["sales_person"]}]
        
        if filters.get("team_details"):
            team_members = check_parent_sales_person(filters["sales_person"])
            sales_person_list.extend({"name": member["name"]} for member in team_members)
    else:
        sales_person_list = frappe.get_list("Sales Person", fields=["name", "employee"])

    if not sales_person_list:
        return []

    employee_details = {
        sp['name']: frappe.db.get_value("Employee", sp['employee'], ["name", "employee_name", "designation"], as_dict=True)
        for sp in sales_person_list if sp.get('employee')
    }

    sales_person_data = {
        sp["name"]: {
            "sales_person_name": sp["name"],
            "employee_id": employee_details.get(sp["name"], {}).get("name"),
            "employee_name": employee_details.get(sp["name"], {}).get("employee_name"),
            "employee_designation": employee_details.get(sp["name"], {}).get("designation"),
            "total_lead_count": 0,
            "weekly_leads": {},
            "weekly_targets": {} 
        }
        for sp in sales_person_list
    }

    lead_data = frappe.db.sql("""
        SELECT 
            sp.name AS sales_person_name, 
            DAY(l.creation) AS day, 
            WEEK(l.creation) - WEEK(DATE_SUB(l.creation, INTERVAL DAY(l.creation) - 1 DAY)) + 1 AS week,
            COUNT(DISTINCT l.name) AS lead_count,
            dlt.target AS daily_lead_target,
            dlt.date AS from_date,
            dlt.to AS to_date
        FROM `tabSales Person` sp
        LEFT JOIN `tabLead` l ON l.custom_sales_person = sp.name 
                            AND MONTH(l.creation) = %(month)s 
                            AND YEAR(l.creation) = %(year)s
        LEFT JOIN `tabDaily Lead Target` dlt ON dlt.parent = sp.name
        WHERE sp.name IN %(sales_person_list)s
        GROUP BY sp.name, WEEK(l.creation)
    """, {
        "month": filters["month"], 
        "year": filters["year"], 
        "sales_person_list": tuple(sp["name"] for sp in sales_person_list)
    }, as_dict=True)

    # Process lead data
    week_totals = {}
    for row in lead_data:
        sales_person = sales_person_data[row["sales_person_name"]]
        week_key = f"week_{row['week']}"
        # print(row['week'])
        sales_person["weekly_leads"][week_key] = row["lead_count"]
        sales_person["total_lead_count"] += row["lead_count"]
        
        if row["daily_lead_target"]:
            days_in_week = 7  # For simplicity, assuming each week is 7 days
            weekly_target = row["daily_lead_target"] * days_in_week
            sales_person["weekly_targets"]["week_2"] = weekly_target
        if week_key not in week_totals:
            week_totals[week_key] = 0
        week_totals[week_key] += row["lead_count"]

    final_data = []
    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_id": data.get("employee_id"),
            "employee_name": data.get("employee_name"),
            "employee_designation": data.get("employee_designation"),
            "total_leads_of_month": data["total_lead_count"]
        }
        
        for i in range(1, (calendar.monthrange(filters['year'], filters['month'])[1] // 7) + 2):
            week_key = f"week_{i}"
            week_leads = data["weekly_leads"].get(week_key, 0)
            week_target = data["weekly_targets"].get(week_key, 0)
            
            
            row_data[week_key] = week_leads
            

            if week_target > 0:
                row_data[f"{week_key}_ratio"] = week_leads / week_target
            else:
                row_data[f"{week_key}_ratio"] = 0

        final_data.append(row_data)

    # Add a total row
    total_row = {
        "sales_person_name": "Total",
        "employee_id": "",
        "employee_name": "",
        "employee_designation": "",
        "total_leads_of_month": sum(week_totals.values())
    }
    
    for i in range(1, (calendar.monthrange(filters['year'], filters['month'])[1] // 7) + 2):
        week_key = f"week_{i}"
        total_row[week_key] = week_totals.get(week_key, 0)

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
            fetch_team_members(member["name"])

    fetch_team_members(sales_person_name)
    return team_members
