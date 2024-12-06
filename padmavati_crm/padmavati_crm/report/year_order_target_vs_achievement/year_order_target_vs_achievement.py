import frappe
from frappe.utils import getdate
import datetime
from datetime import timedelta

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
        {"label": "Sales Person", "fieldname": "sales_person_name", "fieldtype": "Link", "options": "Sales Person", "width": 150},
        {"label": "Employee ID", "fieldname": "employee_id", "fieldtype": "Link", "options": "Employee", "width": 100},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 150},
        {"label": "Designation", "fieldname": "employee_designation", "fieldtype": "Data", "width": 150},
        {"label": "Total Leads of Year", "fieldname": "total_leads_of_year", "fieldtype": "Int", "width": 100},
        {"label": "Annual Target", "fieldname": "annual_target", "fieldtype": "Float", "width": 100}
    ]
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
          AND YEAR(holiday_date) = %(year)s
    """, {"holiday_list": holiday_list, "year": filters['year']}, as_dict=1)

    holiday_results = []
    for holiday in holidays:
        holiday_status = "WO" if holiday['description'] == week_of else "HO"
        holiday_results.append({
            "holiday_date": getdate(holiday['holiday_date']),
            "status": holiday_status
        })
    
    return holiday_results

def get_data(filters):
    sales_person_list = []

    if filters.get("team_details") == 1:
        sales_person_list = check_parent_sales_person(filters.get("sales_person"))
    elif filters.get("sales_person"):
        sales_person_list.append({"name": filters["sales_person"]})
    else:
        sales_person_list = frappe.get_list("Sales Person", fields=["name"])

    if not sales_person_list:
        return []

    sales_person_names = [sp["name"] for sp in sales_person_list]
    sales_person_data = {
        person["name"]: {
            "sales_person_name": person["name"],
            "employee_id": None,
            "employee_name": None,
            "employee_designation": None,
            "total_lead_count": 0,
            "annual_target": 0
        }
        for person in sales_person_list
    }

    query = """
    SELECT 
        sp.name AS sales_person_name, 
        emp.name AS employee_id,
        emp.employee_name AS employee_name, 
        emp.designation AS employee_designation,
        digt.target AS daily_lead_target,
        digt.date AS from_date,
        digt.to_date AS to_date,
        digt.included_sundays AS including_sundays,
        digt.consider_holiday_list AS consider_holiday_list,
        digt.holiday_list AS holiday_list,
        COALESCE(SUM(soi.qty), 0) AS lead_count
    FROM `tabSales Person` sp
    LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
    LEFT JOIN `tabSales Order` so 
        ON so.custom_sales_person = sp.name 
        AND YEAR(so.creation) = %(year)s
    LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name
    LEFT JOIN `tabSales Order Item` soi ON so.name = soi.parent
    WHERE sp.name IN %(sales_person_list)s
    GROUP BY sp.name
    """

    lead_data = frappe.db.sql(query, {
        "year": filters["year"],
        "sales_person_list": tuple(sales_person_names)
    }, as_dict=1)
    total_order = 0
    total_target = 0
    for row in lead_data:
        sales_person = row['sales_person_name']
        sales_person_data[sales_person]['employee_id'] = row.get('employee_id')
        sales_person_data[sales_person]['employee_name'] = row.get('employee_name')
        sales_person_data[sales_person]['employee_designation'] = row.get('employee_designation')

        lead_count = row['lead_count'] or 0 
        from_date = getdate(row['from_date'])
        to_date = getdate(row['to_date'])
        daily_lead_target = row['daily_lead_target'] or 0 
        including_sundays = row.get('including_sundays', 0)
        consider_holiday_list = row.get('consider_holiday_list', 0)
        holiday_list = row.get('holiday_list')
        holidays = get_employee_holidays(row['employee_id'], filters) if holiday_list else []
        holiday_dates = {holiday["holiday_date"] for holiday in holidays if holiday["status"] == "HO"}

        # Adjust the date range to the selected year
        from_date = max(from_date, datetime.date(filters['year'], 1, 1))
        to_date = min(to_date, datetime.date(filters['year'], 12, 31))
        total_days = (to_date - from_date).days + 1
        all_days_in_year = [from_date + timedelta(days=i) for i in range(total_days)]
        
        weekdays_in_target_range = [
                day for day in all_days_in_year 
                if (including_sundays or day.weekday() != 6) 
                and (day not in holiday_dates if consider_holiday_list else True)
            ]


        annual_target = daily_lead_target * len(weekdays_in_target_range)
        sales_person_data[sales_person]['annual_target'] = annual_target
        sales_person_data[sales_person]['total_lead_count'] = lead_count
        total_order += lead_count
        total_target += annual_target
    final_data = []
    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_id": data.get('employee_id'),
            "employee_name": data.get('employee_name'),
            "employee_designation": data.get('employee_designation'),
            "total_leads_of_year": data['total_lead_count'],
            "annual_target": data['annual_target']
        }
        final_data.append(row_data)

    total_row = {
        "sales_person_name": "Total",
        "employee_id": "",
        "employee_name": "",
        "employee_designation": "",
        "total_leads_of_year": total_order,
        "annual_target": total_target
    }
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