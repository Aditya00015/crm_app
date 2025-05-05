import calendar
from frappe.utils import getdate
import frappe
from datetime import timedelta
import datetime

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
            "width": 150
        },
        {"label": "Employee ID", "fieldname": "employee_id", "fieldtype": "Link", "options": "Employee", "width": 100},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 150},
        {"label": "Designation", "fieldname": "employee_designation", "fieldtype": "Data", "width": 150},
    ]

    week_start_day = get_week_start_day()
    weeks = get_weeks_in_month(filters['year'], filters['month'], week_start_day)

    for i, (start, end) in enumerate(weeks, 1):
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
            "weekly_leads": {},
            "total_lead_count": 0,
            "weekly_targets": {}
        }
        for person in sales_person_list
    }

    week_start_day = get_week_start_day()
    weeks = get_weeks_in_month(filters['year'], filters['month'], week_start_day)

    query = """
    SELECT 
        sp.name AS sales_person_name, 
        emp.name AS employee_id,
        emp.employee_name AS employee_name, 
        emp.designation AS employee_designation,
        dlt.target AS daily_lead_target,
        dlt.date AS from_date,
        dlt.to AS to_date,
        dlt.including_sundays AS including_sundays,
        dlt.consider_holiday_list AS consider_holiday_list,
        dlt.holiday_list AS holiday_list,
        DATE(l.creation) AS lead_date,
        COUNT(DISTINCT l.name) AS lead_count
    FROM `tabSales Person` sp
    LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
    LEFT JOIN `tabLead` l ON l.custom_sales_person = sp.name 
        AND MONTH(l.creation) = %(month)s 
        AND YEAR(l.creation) = %(year)s
    LEFT JOIN `tabDaily Lead Target` dlt ON dlt.parent = sp.name
    WHERE sp.name IN %(sales_person_list)s
    GROUP BY sp.name, DATE(l.creation)
    """

    lead_data = frappe.db.sql(query, {
        "month": filters["month"],
        "year": filters["year"],
        "sales_person_list": tuple(sales_person_names)
    }, as_dict=1)

    for row in lead_data:
        sales_person = row['sales_person_name']
        sales_person_data[sales_person]['employee_id'] = row.get('employee_id')
        sales_person_data[sales_person]['employee_name'] = row.get('employee_name')
        sales_person_data[sales_person]['employee_designation'] = row.get('employee_designation')

        lead_date = row['lead_date']
        lead_count = row['lead_count']
        from_date = getdate(row['from_date'])
        to_date = getdate(row['to_date'])
        daily_lead_target = row['daily_lead_target']
        including_sundays = row.get('including_sundays', 0)
        consider_holiday_list = row.get('consider_holiday_list', 0)
        holiday_list = row.get('holiday_list')
        holidays = get_employee_holidays(row['employee_id'], filters) if holiday_list else []
        holiday_dates = {holiday["holiday_date"] for holiday in holidays if holiday["status"] == "HO"}
        # print(holiday_dates)

        if daily_lead_target is None:
            daily_lead_target = 0

        for i, (start, end) in enumerate(weeks, 1):
            week_key = f"week_{i}"
            total_days = (min(end, to_date) - max(start, from_date)).days + 1

            week_days = [max(start, from_date) + timedelta(days=i) for i in range(total_days)]
            weekdays_in_target_range = [
                day for day in week_days 
                if (including_sundays or day.weekday() != 6) 
                and (day not in holiday_dates if consider_holiday_list else True)
            ]

            print(weekdays_in_target_range)
            weekly_target = daily_lead_target * len(weekdays_in_target_range)
            sales_person_data[sales_person]['weekly_targets'][week_key] = weekly_target

            if week_key not in sales_person_data[sales_person]['weekly_leads']:
                sales_person_data[sales_person]['weekly_leads'][week_key] = 0

            if lead_date and start <= lead_date <= end:
                sales_person_data[sales_person]['weekly_leads'][week_key] += lead_count
                sales_person_data[sales_person]['total_lead_count'] += lead_count

        final_data = []
    total_leads_of_month = 0
    weekly_totals = {f"week_{i}": 0 for i in range(1, len(weeks) + 1)}

    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_id": data.get('employee_id'),
            "employee_name": data.get('employee_name'),
            "employee_designation": data.get('employee_designation'),
            "total_leads_of_month": data['total_lead_count']
        }

        total_leads_of_month += data['total_lead_count']

        for i in range(1, len(weeks) + 1):
            week_key = f"week_{i}"
            lead_count = data['weekly_leads'].get(week_key, 0)
            weekly_target = data['weekly_targets'].get(week_key, 0)
            weekly_totals[week_key] += lead_count
            row_data[week_key] = f"{lead_count}/{weekly_target}"

        final_data.append(row_data)

    totals_row = {
        "sales_person_name": "Total",
        "employee_id": "",
        "employee_name": "",
        "employee_designation": "",
        "total_leads_of_month": total_leads_of_month
    }
    for i in range(1, len(weeks) + 1):
        week_key = f"week_{i}"
        totals_row[week_key] = weekly_totals[week_key]

    final_data.append(totals_row)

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


def get_week_start_day():
    week_start_day = frappe.db.get_value("System Settings", "System Settings", "week_start_day")
    return week_start_day if week_start_day else "Monday"

def get_weeks_in_month(year, month, week_start_day):
    week_start_map = {
        "Monday": 0,
        "Tuesday": 1,
        "Wednesday": 2,
        "Thursday": 3,
        "Friday": 4,
        "Saturday": 5,
        "Sunday": 6
    }
    start_day = week_start_map.get(week_start_day, 0)
    

    first_day = datetime.date(year, month, 1)
    last_day = datetime.date(year, month, calendar.monthrange(year, month)[1])

    week_start = first_day - timedelta(days=(first_day.weekday() - start_day) % 7)
    weeks = []

    while week_start <= last_day:
        week_end = week_start + timedelta(days=6)
        weeks.append((max(week_start, first_day), min(week_end, last_day)))
        week_start += timedelta(days=7)
    

    return weeks