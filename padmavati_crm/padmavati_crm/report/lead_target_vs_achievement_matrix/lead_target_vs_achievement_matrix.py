
import calendar
from frappe.utils import getdate, getdate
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
    sales_person_list = []

    # Get sales person list based on selected sales person
    if filters.get("team_details") == 1:
        sales_person_list = check_parent_sales_person(filters.get("sales_person"))
    elif filters.get("sales_person"):
        sales_person_list.append({"name": filters["sales_person"]})
    else:
        sales_person_list = frappe.get_list("Sales Person", fields=["name"])

    # Ensure sales_person_list is not empty before proceeding
    if not sales_person_list:
        return []

    sales_person_names = [sp["name"] for sp in sales_person_list]

    # Initialize the sales person data dictionary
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
            emp.employee_name AS employee_name, 
            emp.designation AS employee_designation,
            dlt.target AS daily_lead_target,
            DAY(l.creation) AS day, 
            dlt.date AS from_date,
            dlt.to AS to_date,
            dlt.including_sundays AS including_sundays,
            dlt.consider_holiday_list AS consider_holiday_list,
            COUNT(DISTINCT l.name) AS lead_count
        FROM `tabSales Person` sp
        LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
        LEFT JOIN `tabLead` l ON l.custom_sales_person = sp.name AND MONTH(l.creation) = %(month)s AND YEAR(l.creation) = %(year)s
        LEFT JOIN `tabDaily Lead Target` dlt ON dlt.parent = sp.name
        WHERE sp.name IN %(sales_person_list)s
        GROUP BY sp.name, DAY(l.creation)
    """

    lead_data = frappe.db.sql(query, {
        "month": filters["month"], 
        "year": filters["year"], 
        "sales_person_list": tuple(sales_person_names),  # Use tuple for SQL IN clause
        "company": filters.get('company')
    }, as_dict=1)


    sales_person_data = {}
    day_totals = {} 
    
    for row in lead_data:
        if row['sales_person_name'] not in sales_person_data:
            employee_holidays = get_employee_holidays(row['employee_id'], filters)
            employee_leaves = get_employee_leaves(row['employee_id'], filters)
            
            # Initialize total leads
            sales_person_data[row['sales_person_name']] = {
                "sales_person_name": row['sales_person_name'],
                "employee_id": row['employee_id'],
                "employee_name": row['employee_name'],
                "employee_designation": row['employee_designation'],
                "daily_lead_target": row['daily_lead_target'],
                "from_date": row['from_date'],
                "to_date": row['to_date'],
                "including_sundays": row['including_sundays'],
                "consider_holiday_list": row['consider_holiday_list'],
                "day_leads": {},
                "holidays": employee_holidays,
                "leaves": employee_leaves,
                "total_leads": 0  
            }
        
        day_key = f"day_{row['day']}"
        lead_count = row['lead_count']
        
        sales_person_data[row['sales_person_name']]["day_leads"][day_key] = lead_count
        sales_person_data[row['sales_person_name']]["total_leads"] += lead_count  # Accumulate total leads
        
        if day_key not in day_totals:
            day_totals[day_key] = 0
        day_totals[day_key] += lead_count

    final_data = []
    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_id": data['employee_id'],
            "employee_name": data['employee_name'],
            "employee_designation": data['employee_designation'],
            "total_leads_of_month": data["total_leads"],  
            "consider_holiday_list": data["consider_holiday_list"],
            "including_sundays": data["including_sundays"],
        }
        
        for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
            day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
            day_key = f"day_{day}"
            lead_count = data["day_leads"].get(day_key, 0)
            daily_target = data['daily_lead_target']
            from_date = data['from_date']
            to_date = data['to_date']
            holiday_status = next((h['status'] for h in data["holidays"] if h["holiday_date"] == day_date), None)
            leave_status = day_date in data['leaves'] 
            if leave_status:
                row_data[day_key] = '<span style="color: purple;">Leave</span>'
            elif holiday_status == "WO":
                if row_data.get("including_sundays") == 1:
                    # Convert lead_count and daily_target to integers or floats as needed
                    try:
                        str(lead_count)  # Convert to float if decimals are expected
                        str(daily_target)  # Convert to float if decimals are expected
                        if lead_count >= daily_target:
                            row_data[day_key] = f'<span style="color: green;">{lead_count}/{daily_target}</span>'
                        else:
                            row_data[day_key] = f'<span style="color: red;">{lead_count}/{daily_target}</span>'
                    except ValueError:
                        row_data[day_key] = "Invalid data"
                else:
                    row_data[day_key] = '<span style="color: orange;">WO</span>'
            elif holiday_status == "HO":
                if row_data.get("consider_holiday_list") == 0:
                    # Convert lead_count and daily_target to integers or floats as needed
                    try:
                        lead_count_num = str(lead_count)  # Convert to float if decimals are expected
                        daily_target_num = str(daily_target)  # Convert to float if decimals are expected
                        if lead_count >= daily_target:
                            row_data[day_key] = f'<span style="color: green;">{lead_count}/{daily_target}</span>'
                        else:
                            row_data[day_key] = f'<span style="color: red;">{lead_count}/{daily_target}</span>'
                    except ValueError:
                        row_data[day_key] = "Invalid data"
                else:
                    row_data[day_key] = '<span style="color: blue;">Ho</span>'
            else:
                if daily_target is None or daily_target == 0:  
                    if lead_count > 0:
                        row_data[day_key] = f'{lead_count}' 
                    else:
                        row_data[day_key] = "N/A"  
                else:
                    if from_date and to_date and from_date <= day_date <= to_date:
                        if lead_count >= daily_target:
                            row_data[day_key] = f'<span style="color: green;">{lead_count}/{daily_target}</span>'
                        else:
                            row_data[day_key] = f'<span style="color: red;">{lead_count}/{daily_target}</span>'
                    else:
                        row_data[day_key] = "N/A"
        
        final_data.append(row_data)
    
    total_row = {
        "sales_person_name": "Total",
        "employee_id": "",
        "employee_name": "",
        "employee_designation": "",
        "total_leads_of_month": sum(day_totals.values()), 
    }
    
    for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
        day_key = f"day_{day}"
        total_row[day_key] = day_totals.get(day_key, 0) 
    final_data.append(total_row) 
    return final_data



def check_parent_sales_person(sales_person_name):
    # This function returns a list of sales persons under the given sales_person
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
            # Recursive call to fetch sub-team members
            fetch_team_members(member['name'])

    # Start the recursive fetching
    fetch_team_members(sales_person_name)
    # Include the parent sales person in the list as well
    team_members.append({"name": sales_person_name})

    return team_members








