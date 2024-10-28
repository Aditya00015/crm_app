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
        weekday_name = day_date.strftime('%a')  # Get weekday abbreviation (Mon, Tue, etc.)
        week_num = day_date.strftime('%W')  # Get week number

        # Check if it's a Sunday and mark it with the week number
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
    
    # Column for total sales orders quantity in the month
    columns.append({
        "label": "Total Quantity of Sales Orders",
        "fieldname": "total_quantity",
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
    # Get all sales persons
    sales_persons = frappe.db.sql("""
        SELECT name, employee
        FROM `tabSales Person`
    """, as_dict=True)

    sales_person_data = {}
    day_totals = {} 

    # Initialize data for each salesperson
    for person in sales_persons:
        employee_holidays = get_employee_holidays(person.employee, filters)
        employee_leaves = get_employee_leaves(person.employee, filters)

        sales_person_data[person.name] = {
            "sales_person_name": person.name,
            "employee_id": person.employee,
            "employee_name": frappe.db.get_value('Employee', person.employee, 'employee_name'),
            "employee_designation": frappe.db.get_value('Employee', person.employee, 'designation'),
            "daily_order_target": 0,  # Initialize with zero or a relevant target
            "holidays": employee_holidays,
            "leaves": employee_leaves,
            "day_orders": {},
            "total_quantity": 0
        }

        # Initialize day orders to zero
        for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
            day_key = f"day_{day}"
            sales_person_data[person.name]["day_orders"][day_key] = 0

    # Query sales orders
    query = """
        SELECT 
            sp.name AS sales_person_name, 
            emp.name AS employee_id,
            emp.employee_name AS employee_name, 
            emp.designation AS employee_designation,
            DAY(so.creation) AS day, 
            SUM(sod.qty) AS total_qty
        FROM `tabSales Person` sp
        LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
        LEFT JOIN `tabSales Order` so ON so.custom_sales_person = sp.name
        LEFT JOIN `tabSales Order Item` sod ON sod.parent = so.name
        WHERE MONTH(so.creation) = %(month)s AND YEAR(so.creation) = %(year)s
        GROUP BY sp.name, DAY(so.creation)
    """
    
    sales_order_data = frappe.db.sql(query, filters, as_dict=1)
	
    for row in sales_order_data:
        day_key = f"day_{row['day']}"
        quantity = row['total_qty']

        # Store quantity for the salesperson
        sales_person_data[row['sales_person_name']]["day_orders"][day_key] += quantity
        sales_person_data[row['sales_person_name']]["total_quantity"] += quantity  # Accumulate total quantity

    final_data = []
    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_id": data['employee_id'],
            "employee_name": data['employee_name'],
            "employee_designation": data['employee_designation'],
            "total_quantity": data["total_quantity"],  # Add total quantity to row data
        }
        
        for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
            day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
            day_key = f"day_{day}"
            quantity = data["day_orders"].get(day_key, 0)

            # Check holiday or leave status
            holiday_status = next((h['status'] for h in data["holidays"] if h["holiday_date"] == day_date), None)
            leave_status = day_date in data['leaves']  # Check if the day is a leave day

            if leave_status:
                row_data[day_key] = '<span style="color: purple;">Leave</span>'  # Mark leave days
            elif holiday_status == "WO":
                row_data[day_key] = '<span style="color: orange;">WO</span>'
            elif holiday_status == "HO":
                row_data[day_key] = '<span style="color: blue;">HO</span>'
            else:
                if quantity > 0:
                    row_data[day_key] = f'{quantity}'  # Show quantity
                else:
                    row_data[day_key] = 0  # Show zero quantity
        
        final_data.append(row_data)

    # Add the total quantity row at the end
    total_row = {
        "sales_person_name": "Total",
        "employee_id": "",
        "employee_name": "",
        "employee_designation": "",
        "total_quantity": sum(item['total_quantity'] for item in final_data),
    }
    
    for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
        day_key = f"day_{day}"
        total_row[day_key] = sum(item["day_orders"].get(day_key, 0) for item in sales_person_data.values())
    
    final_data.append(total_row)
    
    return final_data




def check_parent_sales_person(sales_person_name):
    # This function returns a list of sales persons under the given sales_person
    if not sales_person_name:
        return []

    team_members = []
    
    # Fetch the employee associated with the given sales_person_name
    employee = frappe.db.sql("""
        SELECT employee
        FROM `tabSales Person`
        WHERE name = %(sales_person_name)s
    """, {"sales_person_name": sales_person_name}, as_dict=1)

    # If no employee found, return empty list
    if not employee:
        return []

    employee_name = employee[0]['employee']  # Get the employee name from the result

    def fetch_team_members(parent_name):
        # Query to get child sales persons (team members) under the parent sales person
        members = frappe.db.sql("""
            SELECT name, employee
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
    team_members.append({"name": sales_person_name, "employee": employee_name})

    return team_members

