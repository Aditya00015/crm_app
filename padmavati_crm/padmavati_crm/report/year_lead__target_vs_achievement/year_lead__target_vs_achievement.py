import frappe
from frappe.utils import getdate
import datetime
from datetime import timedelta
from padmavati_crm.padmavati_crm.report.year_order_target_vs_achievement.year_order_target_vs_achievement import check_parent_sales_person
from padmavati_crm.padmavati_crm.report.target_vs_achieved.target_vs_achieved import getTotalDays


def execute(filters=None):
    if not filters:
        filters = {}

    # Set default values for filters
    if not filters.get('year'):
        filters['year'] = getdate().year
    else:
        filters['year'] = int(filters['year'])

    if not filters.get('company'):
        filters['company'] = frappe.defaults.get_user_default("Company")

    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data

def get_columns(filters):
    columns = [
        {"label": "Sales Person", "fieldname": "sales_person_name", "fieldtype": "Link", "options": "Sales Person", "width": 200},
        {"label": "Employee ID", "fieldname": "employee_id", "fieldtype": "Link", "options": "Employee", "width": 200},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 200},
        {"label": "Designation", "fieldname": "employee_designation", "fieldtype": "Data", "width": 200},
        {"label": "Total Leads of Year", "fieldname": "total_leads_of_year", "fieldtype": "Int", "width": 100},
        {"label": "Annual Target", "fieldname": "annual_target", "fieldtype": "Float", "width": 100}
    ]
    return columns

def get_data(filters):
    yearStartDate = datetime.date(filters['year'], 1, 1)
    yearEndDate = datetime.date(filters['year'], 12, 31)
    sales_person = filters.get("sales_person")
    include_team = filters.get("team_details")
    sales_persons = []
    if include_team and sales_person:
        team_sales_persons = check_parent_sales_person(sales_person)
        team_sales_persons = [sp["name"] for sp in team_sales_persons]
        sales_persons = [sales_person] + team_sales_persons
    elif sales_person and not include_team:
        sales_persons = [sales_person]

    if not sales_persons:
        return []
    
    query = """
            SELECT 
                sp.name AS sales_person_name, 
                sp.employee AS employee,
                sp.custom_employee_full_name AS employee_name,
                sp.custom_employee_designation AS designation,
                ta.fromdate AS from_date,
                ta.to_date AS to_date,
                ta.including_sundays,
                ta.working_on_holidays,
                ta.holiday_list,
                ta.daily_lead_target
            FROM 
                `tabSales Person` sp
            LEFT JOIN 
                `tabTarget Assignment` ta 
                ON sp.name = ta.sales_person_id
            WHERE 
                sp.name IN %s
            ORDER BY 
                sp.name
            """

    result = frappe.db.sql(query, (tuple(sales_persons),), as_dict=True)
    adjusted_data = []
    aggregated_data = {}
    finalData = []
    for row in result:
        if row["from_date"] is None or row["to_date"] is None:
            adjusted_data.append(row)
        elif row["from_date"] <= yearEndDate and row["to_date"] >= yearStartDate:
            adjusted_data.append(row)
    for row in adjusted_data:
        days = 1
        if row.get("from_date") and row.get("to_date"):
            days = getTotalDays(
                row["from_date"],
                row["to_date"],
                row["including_sundays"],
                row["working_on_holidays"],
                row["holiday_list"]
            )
        
        target = int(row["daily_lead_target"]) * days if row["daily_lead_target"] else 0
        key = row["sales_person_name"]

        if key in aggregated_data:
            aggregated_data[key]["annual_target"] += target
        else:
            aggregated_data[key] = {
                "sales_person_name": row["sales_person_name"],
                "employee_id": row["employee"],
                "employee_name": row["employee_name"],
                "employee_designation": row["designation"],
                "total_leads_of_year": frappe.db.count("Lead", {
                    "custom_sales_person": row["sales_person_name"],
                    "creation": ["between", [yearStartDate, yearEndDate]]
                }),
                "annual_target": target
            }
    finalData = list(aggregated_data.values())
    return finalData
