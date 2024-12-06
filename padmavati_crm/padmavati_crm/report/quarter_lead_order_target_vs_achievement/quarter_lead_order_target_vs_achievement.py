import frappe
from frappe.utils import getdate
import datetime
from datetime import timedelta
from datetime import date

def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data
def get_current_quarter():
    current_month = datetime.datetime.now().month

    if 1 <= current_month <= 3:
        return 1
    elif 4 <= current_month <= 6:
        return 2
    elif 7 <= current_month <= 9:
        return 3
    else:
        return 4

def get_columns(filters):
    if not filters.get('quarter') or not filters.get('year'):
        filters['quarter'] = get_current_quarter()
        filters['year'] = getdate().year
    else:
        filters['quarter'] = int(filters['quarter'])
        filters['year'] = int(filters['year'])

    columns = [
        {"label": "Sales Person", "fieldname": "sales_person_name", "fieldtype": "Link", "options": "Sales Person", "width": 150},
        {"label": "Employee ID", "fieldname": "employee_id", "fieldtype": "Link", "options": "Employee", "width": 100},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 150},
        {"label": "Designation", "fieldname": "employee_designation", "fieldtype": "Data", "width": 150},
    ]

    quarters = get_quarters_in_year(filters['year'])

    if filters['quarter']: 
        
        start, end = quarters[filters['quarter'] - 1]
        columns.append({
            "label": f"Total Order For a Q{filters['quarter']} ({start.strftime('%d %b')} - {end.strftime('%d %b')})",
            "fieldname": f"quarter_{filters['quarter']}",
            "fieldtype": "float",
            "width": 150
        })
    else:
        current_quarter = get_current_quarter()
        start, end = quarters[current_quarter - 1]
        columns.append({
            "label": f"Total Order For a Q{current_quarter} ({start.strftime('%d %b')} - {end.strftime('%d %b')})",
            "fieldname": f"quarter_{current_quarter}",
            "fieldtype": "float",
            "width": 150
        })
    
   
    
    return columns


def get_quarters_in_year(year):
    quarters = [
        (datetime.date(year, 1, 1), datetime.date(year, 3, 31)),
        (datetime.date(year, 4, 1), datetime.date(year, 6, 30)),
        (datetime.date(year, 7, 1), datetime.date(year, 9, 30)),
        (datetime.date(year, 10, 1), datetime.date(year, 12, 31))
    ]
    return quarters

def get_employee_holidays(employee_id, filters):
    holiday_list = frappe.db.get_value('Employee', employee_id, 'holiday_list')
    
    if not holiday_list:
        return []

    week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')
    
    holidays = frappe.db.sql("""
        SELECT holiday_date, description
        FROM `tabHoliday` 
        WHERE parent = %(holiday_list)s 
          AND MONTH(holiday_date) BETWEEN %(start_month)s AND %(end_month)s 
          AND YEAR(holiday_date) = %(year)s
    """, {"holiday_list": holiday_list, "start_month": (filters['quarter']-1)*3+1, "end_month": filters['quarter']*3, "year": filters['year']}, as_dict=1)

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
            "quarter_leads": {},
            "total_lead_count": 0,
            "quarter_targets": {}
        }
        for person in sales_person_list
    }

    quarters = get_quarters_in_year(filters['year'])

    query = """
    SELECT 
        sp.name AS sales_person_name, 
        emp.name AS employee_id,
        emp.employee_name AS employee_name, 
        emp.designation AS employee_designation,
        digt.target AS daily_lead_target,
        DAY(so.creation) AS day, 
        digt.date AS from_date,
        digt.to_date AS to_date,
        digt.included_sundays AS including_sundays,
        digt.consider_holiday_list AS consider_holiday_list,
        digt.holiday_list AS holiday_list,
        SUM(soi.qty) AS lead_count
    FROM `tabSales Person` sp
    LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
    LEFT JOIN `tabSales Order` so 
        ON so.custom_sales_person = sp.name 

        AND YEAR(so.creation) = %(year)s
    LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name
    LEFT JOIN `tabSales Order Item` soi ON so.name = soi.parent
    WHERE sp.name IN %(sales_person_list)s
    GROUP BY sp.name, DAY(so.creation)
    """

    lead_data = frappe.db.sql(query, {
        "year": filters["year"],
        "sales_person_list": tuple(sales_person_names)
    }, as_dict=1)

    for row in lead_data:
        sales_person = row['sales_person_name']
        sales_person_data[sales_person]['employee_id'] = row.get('employee_id')
        sales_person_data[sales_person]['employee_name'] = row.get('employee_name')
        sales_person_data[sales_person]['employee_designation'] = row.get('employee_designation')

        lead_date = row['day']
        lead_count = row['lead_count']
        from_date = getdate(row['from_date'])
        to_date = getdate(row['to_date'])
        daily_lead_target = row['daily_lead_target']
        including_sundays = row.get('including_sundays', 0)
        consider_holiday_list = row.get('consider_holiday_list', 0)
        holiday_list = row.get('holiday_list')
        holidays = get_employee_holidays(row['employee_id'], filters) if holiday_list else []
        holiday_dates = {holiday["holiday_date"] for holiday in holidays if holiday["status"] == "HO"}
        if daily_lead_target is None:
            daily_lead_target = 0
        if lead_date == None:
            lead_date =0
        for i, (start, end) in enumerate(quarters, 1):
            quarter_key = f"quarter_{i}"
            total_days = (min(end, to_date) - max(start, from_date)).days + 1

            quarter_days = [max(start, from_date) + timedelta(days=i) for i in range(total_days)]
            weekdays_in_target_range = [
                day for day in quarter_days 
                if (including_sundays or day.weekday() != 6) 
                and (day not in holiday_dates if consider_holiday_list else True)
            ]

            quarterly_target = daily_lead_target * len(weekdays_in_target_range)
            sales_person_data[sales_person]['quarter_targets'][quarter_key] = quarterly_target

            if quarter_key not in sales_person_data[sales_person]['quarter_leads']:
                sales_person_data[sales_person]['quarter_leads'][quarter_key] = 0

            lead_date_object = date(int(filters["year"]), start.month, lead_date) if lead_date else None
            if lead_date_object and start <= lead_date_object <= end:
                sales_person_data[sales_person]['quarter_leads'][quarter_key] += lead_count

    final_data = []
    total_leads_by_quarter = {f"quarter_{i}": 0 for i in range(1, len(quarters) + 1)}

    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_id": data.get('employee_id'),
            "employee_name": data.get('employee_name'),
            "employee_designation": data.get('employee_designation'),
        }

        for i in range(1, len(quarters) + 1):
            quarter_key = f"quarter_{i}"
            lead_count = data['quarter_leads'].get(quarter_key, 0)
            quarterly_target = data['quarter_targets'].get(quarter_key, 0)
            row_data[quarter_key] = f"{lead_count}/{quarterly_target}"
            total_leads_by_quarter[quarter_key] += lead_count

        final_data.append(row_data)

    total_row = {
        "sales_person_name": "Total",
        "employee_id": "",
        "employee_name": "",
        "employee_designation": "",
    }

    for i in range(1, len(quarters) + 1):
        quarter_key = f"quarter_{i}"
        total_leads = total_leads_by_quarter[quarter_key]
        total_row[quarter_key] = f"{total_leads}"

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