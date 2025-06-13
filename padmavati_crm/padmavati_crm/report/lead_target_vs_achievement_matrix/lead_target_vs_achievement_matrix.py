
import calendar
from frappe.utils import getdate, getdate
import frappe
from datetime import timedelta
from collections import defaultdict
from padmavati_crm.padmavati_crm.report.year_order_target_vs_achievement.year_order_target_vs_achievement import check_parent_sales_person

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
    ]
    
    for day in range(1, month_days + 1):
        day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
        weekday_name = day_date.strftime('%a')
        week_num = day_date.strftime('%W')

        if weekday_name == 'Sun':
            columns.append({
                "label": f"{day} {weekday_name} (W{week_num})",
                "fieldname": f"day_{day}",
                "fieldtype": "float",
                "width": 80
            })
        else:
            columns.append({
                "label": f"{day} {weekday_name}",
                "fieldname": f"day_{day}",
                "fieldtype": "float",
                "width": 80
            })

    columns.append({
        "label": "Total Leads of Month",
        "fieldname": "total_leads_of_month",
        "fieldtype": "Int",
        "width": 100
    })
    return columns

def get_employee_holidays(employee_id, filters):
    holiday_list = frappe.db.get_value('Employee', employee_id, 'holiday_list')
    if not holiday_list:
        return []

    week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')
    week_of = week_of.strip().lower() if week_of else ""

    holidays = frappe.db.sql("""
        SELECT holiday_date, description
        FROM `tabHoliday` 
        WHERE parent = %(holiday_list)s 
          AND MONTH(holiday_date) = %(month)s 
          AND YEAR(holiday_date) = %(year)s
    """, {"holiday_list": holiday_list, "month": filters['month'], "year": filters['year']}, as_dict=1)

    holiday_results = []
    for holiday in holidays:
        description = holiday['description'].strip().lower() if holiday['description'] else ""
        holiday_status = "WO" if description == week_of else "HO"
        holiday_results.append({
            "holiday_date": getdate(holiday['holiday_date']),
            "status": holiday_status
        })

    return holiday_results


def get_employee_leaves(employee_id, filters):
    leave_data = frappe.db.sql("""
        SELECT from_date, to_date
        FROM `tabLeave Application`
        WHERE employee = %(employee_id)s
          AND status = 'Approved'
          AND docstatus = 1
          AND ((from_date BETWEEN %(start_date)s AND %(end_date)s) OR (to_date BETWEEN %(start_date)s AND %(end_date)s))
    """, {
        "employee_id": employee_id,
        "start_date": f"{filters['year']}-{filters['month']}-01",
        "end_date": f"{filters['year']}-{filters['month']}-{calendar.monthrange(filters['year'], filters['month'])[1]}"
    }, as_dict=1)
    
    leave_dates = []
    for leave in leave_data:
        current_date = leave['from_date']
        while current_date <= leave['to_date']:
            leave_dates.append(getdate(current_date))
            current_date += timedelta(days=1)
    
    return leave_dates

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

    # Target Assignments
    target_assignments = frappe.db.sql("""
        SELECT 
            sp.name AS sales_person_name,
            sp.employee AS employee_id,
            sp.custom_employee_full_name AS employee_name,
            sp.custom_employee_designation AS employee_designation,
            ta.name AS ta_name,
            ta.daily_lead_target,
            ta.fromdate AS from_date,
            ta.to_date AS to_date,
            ta.including_sundays,
            ta.working_on_holidays AS consider_holiday_list
        FROM `tabSales Person` sp
        LEFT JOIN `tabTarget Assignment` ta ON ta.sales_person_id = sp.name
        WHERE ta.sales_person_id IN %(sales_person_list)s
    """, {
        "sales_person_list": tuple(sales_persons)
    }, as_dict=True)

    # Leads
    leads = frappe.db.sql("""
        SELECT 
            l.custom_sales_person AS sales_person_name,
            DAY(l.creation) AS day,
            COUNT(DISTINCT l.name) AS lead_count
        FROM `tabLead` l
        WHERE MONTH(l.creation) = %(month)s
          AND YEAR(l.creation) = %(year)s
          AND l.custom_sales_person IN %(sales_person_list)s
        GROUP BY l.custom_sales_person, DAY(l.creation)
    """, {
        "month": filters["month"],
        "year": filters["year"],
        "sales_person_list": tuple(sales_persons)
    }, as_dict=True)

    lead_map = {(l["sales_person_name"], l["day"]): l["lead_count"] for l in leads}
    sales_data_map = defaultdict(lambda: {
        "total_leads_of_month": 0
    })

    max_days = calendar.monthrange(filters["year"], filters["month"])[1]

    for ta in target_assignments:
        sp_name = ta["sales_person_name"]
        emp_id = ta["employee_id"]

        # Store meta info once
        sales_data_map[sp_name].update({
            "sales_person_name": sp_name,
            "employee_id": emp_id,
            "employee_name": ta["employee_name"],
            "employee_designation": ta["employee_designation"]
        })

        employee_holidays = get_employee_holidays(emp_id, filters)
        employee_leaves = get_employee_leaves(emp_id, filters)

        holiday_dict = {h["holiday_date"]: h["status"] for h in employee_holidays}
        leave_dates = set(employee_leaves)

        for day in range(1, max_days + 1):
            day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
            day_key = f"day_{day}"

            # Skip if day is outside TA range
            if not (ta["from_date"] <= day_date <= ta["to_date"]):
                continue

            lead_count = lead_map.get((sp_name, day), 0)
            try:
                daily_target = float(ta["daily_lead_target"])
            except:
                daily_target = 0

            is_leave = day_date in leave_dates
            holiday_status = holiday_dict.get(day_date)

            if is_leave:
                result = '<span style="color: purple;">Leave</span>'
            elif holiday_status == "WO":
                if ta["including_sundays"]:
                    color = "green" if lead_count >= daily_target else "red"
                    result = f'<span style="color: {color};">{lead_count}/{daily_target}</span>'
                else:
                    result = '<span style="color: orange;">WO</span>'
            elif holiday_status == "HO":
                if ta["consider_holiday_list"]:
                    result = '<span style="color: blue;">Ho</span>'
                else:
                    color = "green" if lead_count >= daily_target else "red"
                    result = f'<span style="color: {color};">{lead_count}/{daily_target}</span>'
            else:
                if daily_target == 0:
                    result = str(lead_count) if lead_count > 0 else "N/A"
                else:
                    color = "green" if lead_count >= daily_target else "red"
                    result = f'<span style="color: {color};">{lead_count}/{daily_target}</span>'

            # Save and update totals
            existing = sales_data_map[sp_name].get(day_key)
            if existing and isinstance(existing, str) and "/" in existing:
                prev_count = int(existing.split("/")[0].split(">")[-1])
                lead_count += prev_count

            sales_data_map[sp_name][day_key] = result
            sales_data_map[sp_name]["total_leads_of_month"] += lead_count
    return list(sales_data_map.values())
