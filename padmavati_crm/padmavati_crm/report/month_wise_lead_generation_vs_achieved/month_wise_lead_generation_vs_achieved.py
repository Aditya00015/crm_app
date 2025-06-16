import calendar
from frappe.utils import getdate
import frappe
from datetime import timedelta
import datetime
from padmavati_crm.padmavati_crm.report.year_order_target_vs_achievement.year_order_target_vs_achievement import check_parent_sales_person
from padmavati_crm.padmavati_crm.report.target_vs_achieved.target_vs_achieved import getTotalDays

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

    columns = [
        {
            "label": "Sales Person",
            "fieldname": "sales_person_name",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 200
        },
        {"label": "Employee ID", "fieldname": "employee_id", "fieldtype": "Link", "options": "Employee", "width": 200},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 200},
        {"label": "Designation", "fieldname": "employee_designation", "fieldtype": "Data", "width": 200},
        {"label": "Lead Target", "fieldname": "monthly_target", "fieldtype": "Int", "width": 150},

    ]

    month_start_date = datetime.date(filters['year'], filters['month'], 1)
    month_end_date = datetime.date(filters['year'], filters['month'], calendar.monthrange(filters['year'], filters['month'])[1])
    
    columns.append({
        "label": f"Total Leads of Month({month_start_date.strftime('%d %b')} - {month_end_date.strftime('%d %b')})",
        "fieldname": "month_leads",
        "fieldtype": "Float",
        "width": 150
    })
    
    return columns

def get_employee_holidays(employee_id, filters):
    holiday_list = frappe.db.get_value('Employee', employee_id, 'holiday_list')
    
    if not holiday_list:
        return []

    week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')
    
    holidays = frappe.db.sql("""
        SELECT holiday_date, description
        FROM `tabHoliday` 
        WHERE parent = %(holiday_list)s 
          AND MONTH(holiday_date) = %(month)s 
          AND YEAR(holiday_date) = %(year)s
    """, {"holiday_list": holiday_list, "month": filters['month'], "year": filters['year']}, as_dict=1)

    holiday_results = []
    for holiday in holidays:
        holiday_status = "WO" if holiday['description'] == week_of else "HO"
        holiday_results.append({
            "holiday_date": getdate(holiday['holiday_date']),
            "status": holiday_status
        })
    return holiday_results

def get_data(filters):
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

    month_start_date = datetime.date(filters['year'], filters['month'], 1)
    month_end_date = datetime.date(filters['year'], filters['month'], calendar.monthrange(filters['year'], filters['month'])[1])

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
        elif row["from_date"] <= month_end_date and row["to_date"] >= month_start_date:
            adjusted_data.append(row)
    print("\n\n\n\n", adjusted_data, month_start_date, "\n\n\n\n")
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
            aggregated_data[key]["monthly_target"] += target
        else:
            aggregated_data[key] = {
                "sales_person_name": row["sales_person_name"],
                "employee_id": row["employee"],
                "employee_name": row["employee_name"],
                "employee_designation": row["designation"],
                "monthly_target": target,
                "month_leads": frappe.db.count("Lead", {
                    "custom_sales_person": row["sales_person_name"],
                    "creation": ["between", [month_start_date, month_end_date]]
                }),
            }
    finalData = list(aggregated_data.values())
    return finalData
