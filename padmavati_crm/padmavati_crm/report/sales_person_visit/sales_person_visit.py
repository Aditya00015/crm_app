import frappe
import calendar
from frappe.utils import getdate
from datetime import timedelta

def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data


def get_columns(filters):
    if not filters.get("month") or not filters.get("year"):
        filters["month"] = getdate().month
        filters["year"] = getdate().year
    else:
        filters["month"] = int(filters["month"])
        filters["year"] = int(filters["year"])
        
    month_days = calendar.monthrange(filters["year"], filters["month"])[1]
    columns = [
        {
            "label": "Sales Person",
            "fieldname": "sales_person",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 300,
        },
        {
            "label": "Employee ID",
            "fieldname": "employee",
            "fieldtype": "Data",
            "width": 300,
        },
        {
            "label": "Sales Person Designation",
            "fieldname": "custom_employee_designation",
            "fieldtype": "Link",
            "options": "Designation",
            "width": 300,
        },
    ]
    
    for day in range(1, month_days + 1):
        day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
        weekday_name = day_date.strftime("%a")
        columns.append(
            {
                "label": f"{day} {weekday_name}",
                "fieldname": f"day_{day}",
                "fieldtype": "Data",
                "width": 80,
            }
        )
    
    columns.append({
        "label": "Total",
        "fieldname": "total_sales",
        "fieldtype": "Data",
        "width": 80,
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

    if filters.get("team_details") == 1:
        sales_person_list = check_parent_sales_person(filters.get("sales_person"))
    elif filters.get("sales_person"):
        sales_person_list = frappe.get_list(
            "Sales Person",
            filters={"name": filters["sales_person"]},
            fields=["name", "custom_employee_designation", "employee"],
        )
    elif not filters.get("sales_person"):
        sales_person_list = frappe.get_list(
            "Sales Person", fields=["name", "custom_employee_designation", "employee"]
        )

    sales_person_data = {
        person["name"]: {
            "sales_person": person["name"],
            "custom_employee_designation": person["custom_employee_designation"],
            "employee": person["employee"],
            **{f"day_{day}": 0 for day in range(1, 32)}, 
            "holidays": [],
            "leaves": [],
            "total_sales": 0  
        }
        for person in sales_person_list
    }

    day_event_counts = {f"day_{day}": 0 for day in range(1, 32)}

    for person in sales_person_list:
        employee_id = person["employee"]
        holidays = get_employee_holidays(employee_id, filters)
        leaves = get_employee_leaves(employee_id, filters)

        sales_person_data[person["name"]]["holidays"] = holidays
        sales_person_data[person["name"]]["leaves"] = leaves

    event_filters = {
        "status": "Closed",
        "starts_on": [
            "between",
            [
                f"{filters['year']}-{filters['month']}-01",
                f"{filters['year']}-{filters['month']}-{calendar.monthrange(filters['year'], filters['month'])[1]}",
            ],
        ],
    }

    if filters.get("sales_person") and not filters.get("team_details"):
        event_filters["custom_sales_person"] = filters.get("sales_person")

    events = frappe.get_list(
        "Event",
        fields=["custom_sales_person", "starts_on", "name"],
        filters=event_filters,
    )

    for event in events:
        sales_person = event["custom_sales_person"]
        event_date = getdate(event["starts_on"])
        event_day = event_date.day

        if sales_person in sales_person_data:
            day_key = f"day_{event_day}"
            sales_person_data[sales_person][day_key] += 1
            sales_person_data[sales_person]["total_sales"] += 1 
            day_event_counts[day_key] += 1

    for person in sales_person_data.values():
        holiday_dates_set = {holiday['holiday_date'].day: holiday['status'] for holiday in person["holidays"]}

        for day in range(1, 32): 
            holiday_key = f"day_{day}"
            if holiday_key in person:
                if day in holiday_dates_set:
                    status = holiday_dates_set[day]
                    if status == "WO":
                        person[holiday_key] = '<span style="color: orange;">WO</span>'
                    elif status == "HO":
                        person[holiday_key] = '<span style="color: blue;">HO</span>'
                    else:
                        person[holiday_key] = '' 
                else:
                    continue 

        for leave in person["leaves"]:
            leave_date = leave.day
            leave_key = f"day_{leave_date}"
            if leave_key in person:
                person[leave_key] = '<span style="color: purple;">Leave</span>' 

    summary_row = {
        "sales_person": "Total Events",
        "custom_employee_designation": "",
        "employee": "",
        "total_sales": sum(day_event_counts.values()),
    }

    for day in range(1, 32):
        day_key = f"day_{day}"
        summary_row[day_key] = day_event_counts[day_key]

    sales_person_data_list = list(sales_person_data.values())
    sales_person_data_list.append(summary_row)

    return sales_person_data_list


def check_parent_sales_person(sales_person):
    final_record = []
    current_sales_person = frappe.get_list("Sales Person", filters={"name" : sales_person}, fields=["name", "custom_employee_designation", "employee"])
    final_record.append(current_sales_person[0])

    def recursive_check(current_sales_person):
        sales_person_list = frappe.get_list(
            "Sales Person",
            filters={"parent_sales_person": current_sales_person},
            fields=["name", "custom_employee_designation", "employee"]
        )
        
        for sp in sales_person_list:
            if sp not in final_record:  
                final_record.append(sp)
                recursive_check(sp["name"])  

    recursive_check(sales_person)

    return final_record
