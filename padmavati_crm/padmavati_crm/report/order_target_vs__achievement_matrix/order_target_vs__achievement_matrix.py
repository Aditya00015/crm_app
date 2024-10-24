# # Copyright (c) 2024, Sanskar and contributors
# # For license information, please see license.txt

# import calendar
# from frappe.utils import getdate
# import frappe

# def execute(filters=None):
#     if not filters:
#         filters = {}
    
#     # Set default month and year if not provided
#     filters["month"] = filters.get("month", getdate().month)
#     filters["year"] = filters.get("year", getdate().year)

#     columns = get_columns(filters)
#     data = get_data(filters)

#     return columns, data

# def get_columns(filters):
#     # Convert filters to integers
#     filters["month"] = int(filters["month"])
#     filters["year"] = int(filters["year"])

#     month_days = calendar.monthrange(filters["year"], filters["month"])[1]

#     columns = [
#         {
#             "label": "Sales Person",
#             "fieldname": "sales_person_name",
#             "fieldtype": "Link",  # Changed to Link
#             "options": "Sales Person",  # Specify the doctype
#             "width": 150,
#         },
#         {
#             "label": "Employee Full Name",
#             "fieldname": "employee_full_name",
#             "fieldtype": "Link",  # Changed to Link
#             "options": "Employee",  # Specify the doctype
#             "width": 200,
#         },
#         {
#             "label": "Designation",
#             "fieldname": "designation",
#             "fieldtype": "Data",
#             "width": 150,
#         },
#     ]

#     for day in range(1, month_days + 1):
#         day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
#         weekday_name = day_date.strftime("%a")
#         columns.append(
#             {
#                 "label": f"{day} {weekday_name}",
#                 "fieldname": f"day_{day}",
#                 "fieldtype": "float",
#                 "width": 80,
#             }
#         )

#     return columns

# def get_employee_holidays(employee_id, filters):
#     # Fetch the holiday list for the employee
#     holiday_list = frappe.db.get_value('Employee', employee_id, 'holiday_list')
    
#     if not holiday_list:
#         return []

#     # Fetch the week_of field from the Holiday List doctype
#     week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')
    
#     # Fetch holidays from the Holiday child table, month and year specific
#     holidays = frappe.db.sql("""
#         SELECT holiday_date, description
#         FROM `tabHoliday` 
#         WHERE parent = %(holiday_list)s 
#           AND MONTH(holiday_date) = %(month)s 
#           AND YEAR(holiday_date) = %(year)s
#     """, {"holiday_list": holiday_list, "month": filters['month'], "year": filters['year']}, as_dict=1)

#     # Determine whether it's a "WO" (Week Off) or "HO" (Holiday)
#     holiday_results = []
#     for holiday in holidays:
#         holiday_status = "WO" if holiday['description'] == week_of else "HO"
#         holiday_results.append({
#             "holiday_date": getdate(holiday['holiday_date']),
#             "status": holiday_status
#         })
    
#     return holiday_results

# def get_data(filters):
#     query = """
#         SELECT 
#             sp.name AS sales_person_name, 
#             emp.name AS employee_id, 
#             emp.employee_name AS employee_full_name,
#             emp.designation AS designation,
#             digt.target AS daily_lead_target,
#             DAY(so.creation) AS day, 
#             digt.date AS from_date,
#             digt.item_group AS item_group,
#             digt.to_date AS to_date,
#             COUNT(DISTINCT so.name) AS lead_count  -- Count distinct leads to avoid duplicates
#         FROM `tabSales Person` sp
#         JOIN `tabEmployee` emp ON sp.employee = emp.name
#         LEFT JOIN `tabSales Order` so ON so.custom_sales_person = sp.name
#         LEFT JOIN `tabSales Order Item` soitem ON soitem.parent = so.name  -- Join Sales Order Item
#         LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name
#         WHERE MONTH(so.creation) = %(month)s AND YEAR(so.creation) = %(year)s
#     """

#     conditions = []
#     if filters.get("sales_person"):
#         conditions.append("sp.name = %(sales_person)s")

#     if filters.get("company"):
#         conditions.append("so.company = %(company)s")

#     if conditions:
#         query += " AND " + " AND ".join(conditions)

#     query += " GROUP BY sp.name, DAY(so.creation)"

#     lead_data = frappe.db.sql(query, filters, as_dict=1)

#     sales_person_data = {}

#     for row in lead_data:
#         if row["sales_person_name"] not in sales_person_data:
#             sales_person_data[row["sales_person_name"]] = {
#                 "sales_person_name": row["sales_person_name"],
#                 "employee_full_name": row["employee_full_name"],
#                 "designation": row["designation"],
#                 "daily_lead_target": row["daily_lead_target"],
#                 "from_date": row["from_date"],
#                 "to_date": row["to_date"],
#                 "day_leads": {},
#                 "holidays": get_employee_holidays(row["employee_id"], filters)  # Fetch holidays here
#             }

#         day_key = f"day_{row['day']}"
#         sales_person_data[row["sales_person_name"]]["day_leads"][day_key] = row["lead_count"]

#     final_data = []
#     for person, data in sales_person_data.items():
#         row_data = {
#             "sales_person_name": person,
#             "employee_full_name": data["employee_full_name"],
#             "designation": data["designation"],
#         }

#         for day in range(1, calendar.monthrange(filters["year"], filters["month"])[1] + 1):
#             day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
#             day_key = f"day_{day}"
#             lead_count = data["day_leads"].get(day_key, 0)
#             daily_target = data["daily_lead_target"]
#             from_date = data["from_date"]
#             to_date = data["to_date"]

#             # Check for holiday status
#             holiday_status = next((h['status'] for h in data["holidays"] if h["holiday_date"] == day_date), None)

#             if holiday_status == "WO":
#                 row_data[day_key] = '<span style="color: orange;">WO</span>'
#             elif holiday_status == "HO":
#                 row_data[day_key] = '<span style="color: blue;">HO</span>'
#             else:
#                 if from_date and to_date and from_date <= day_date <= to_date:
#                     if lead_count >= daily_target:
#                         row_data[day_key] = f'<span style="color: green;">{lead_count}/{daily_target}</span>'
#                     else:
#                         row_data[day_key] = f'<span style="color: red;">{lead_count}/{daily_target}</span>'
#                 else:
#                     row_data[day_key] = "N/A"

#         final_data.append(row_data)

#     return final_data



# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import calendar
from frappe.utils import getdate
import frappe
from datetime import timedelta  # Add this line
# Other import statements...

def execute(filters=None):
    if not filters:
        filters = {}
    
    # Print filters for debugging
    print("Filters before assignment:", filters)

    # Set default month and year if not provided
    filters["month"] = filters.get("month", getdate().month)
    filters["year"] = filters.get("year", getdate().year)

    # Print filters after assignment
    print("Filters after assignment:", filters)

    columns = get_columns(filters)
    data = get_data(filters)

    return columns, data


def get_columns(filters):
    # Convert filters to integers
    filters["month"] = int(filters["month"])
    filters["year"] = int(filters["year"])

    month_days = calendar.monthrange(filters["year"], filters["month"])[1]

    columns = [
        {
            "label": "Sales Person",
            "fieldname": "sales_person_name",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 150,
        },
        {
            "label": "Employee Full Name",
            "fieldname": "employee_full_name",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 200,
        },
        {
            "label": "Designation",
            "fieldname": "designation",
            "fieldtype": "Data",
            "width": 150,
        },
    ]

    # Add columns for each day of the month
    for day in range(1, month_days + 1):
        day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
        weekday_name = day_date.strftime("%a")
        columns.append(
            {
                "label": f"{day} {weekday_name}",
                "fieldname": f"day_{day}",
                "fieldtype": "float",
                "width": 80,
            }
        )

    # Add a column for month total
    columns.append(
        {
            "label": "Month Total",
            "fieldname": "month_total",
            "fieldtype": "Float",
            "width": 100,
        }
    )

    return columns

def get_employee_holidays(employee_id, filters):
    # Fetch the holiday list for the employee
    holiday_list = frappe.db.get_value('Employee', employee_id, 'holiday_list')

    if not holiday_list:
        return []

    # Fetch the week_of field from the Holiday List doctype
    week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')

    # Fetch holidays from the Holiday child table, month and year specific
    holidays = frappe.db.sql("""
        SELECT holiday_date, description
        FROM `tabHoliday` 
        WHERE parent = %(holiday_list)s 
          AND MONTH(holiday_date) = %(month)s 
          AND YEAR(holiday_date) = %(year)s
    """, {"holiday_list": holiday_list, "month": filters['month'], "year": filters['year']}, as_dict=1)

    # Determine whether it's a "WO" (Week Off) or "HO" (Holiday)
    holiday_results = []
    for holiday in holidays:
        holiday_status = "WO" if holiday['description'] == week_of else "HO"
        holiday_results.append({
            "holiday_date": getdate(holiday['holiday_date']),
            "status": holiday_status
        })

    return holiday_results

def get_employee_leaves(employee_id, filters):
    # Fetch leaves for the employee within the specified month and year
    leaves = frappe.db.sql("""
        SELECT from_date, to_date, leave_type
        FROM `tabLeave Application`
        WHERE employee = %(employee_id)s 
          AND (MONTH(from_date) = %(month)s OR MONTH(to_date) = %(month)s)
          AND (YEAR(from_date) = %(year)s OR YEAR(to_date) = %(year)s)
    """, {"employee_id": employee_id, "month": filters['month'], "year": filters['year']}, as_dict=1)

    leave_results = []
    for leave in leaves:
        leave_date_range = [leave['from_date'] + timedelta(days=i) for i in range((leave['to_date'] - leave['from_date']).days + 1)]
        for leave_date in leave_date_range:
            leave_results.append({
                "leave_date": getdate(leave_date),
                "leave_type": leave['leave_type']
            })
    
    return leave_results

def get_data(filters):
    sales_person_list = []

    if filters.get("team_details") == 1:
        # Get team members under the selected sales person
        sales_person_list = check_parent_sales_person(filters.get("sales_person"))
    elif filters.get("sales_person"):
        # If only one sales person is selected, use it directly
        sales_person_list.append({"name": filters["sales_person"]})
    else:
        # If no sales person is selected, get all sales persons
        sales_person_list = frappe.get_list("Sales Person", fields=["name"])

    # Initialize a dictionary to store sales person data
    sales_person_data = {
        person["name"]: {"sales_person": person["name"]} for person in sales_person_list
    }


    # query = """
    #     SELECT 
    #         sp.name AS sales_person_name, 
    #         emp.name AS employee_id, 
    #         emp.employee_name AS employee_full_name,
    #         emp.designation AS designation,
    #         digt.target AS daily_lead_target,
    #         DAY(so.creation) AS day, 
    #         digt.date AS from_date,
    #         digt.to_date AS to_date,
    #         COUNT(DISTINCT so.name) AS lead_count  -- Count distinct leads to avoid duplicates
    #     FROM `tabSales Person` sp
    #     LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
    #     LEFT JOIN `tabSales Order` so 
    #     ON so.custom_sales_person = sp.name AND MONTH(so.creation) = %(month)s AND YEAR(so.creation) = %(year)s
    #     LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name

    # """
    query = """
        SELECT 
            sp.name AS sales_person_name, 
            emp.name AS employee_id, 
            emp.employee_name AS employee_full_name,
            emp.designation AS designation,
            digt.target AS daily_lead_target,
            DAY(so.creation) AS day, 
            digt.date AS from_date,
            digt.to_date AS to_date,
            COUNT(DISTINCT so.name) AS lead_count  -- Count distinct leads to avoid duplicates
        FROM `tabSales Person` sp
        LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
        LEFT JOIN `tabSales Order` so ON so.custom_sales_person = sp.name AND MONTH(so.creation) = %(month)s AND YEAR(so.creation) = %(year)s
        LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name
    """

    conditions = []
    if filters.get("sales_person"):
        print("\n\n\n\n\n\nsales person",sales_person_list)
        conditions.append("sp.name IN %(sales_person_list)s")

    if filters.get("company"):
        conditions.append("so.company = %(company)s")

    if conditions:
        query += " AND " + " AND ".join(conditions)

    query += " GROUP BY sp.name, DAY(so.creation)"

    # lead_data = frappe.db.sql(query, filters, as_dict=1)
    lead_data = frappe.db.sql(query, {"month": filters["month"], "year": filters["year"], "sales_person_list": [sp["name"] for sp in sales_person_list], "company": filters.get('company')}, as_dict=1)
    print(lead_data,"\n\n\n\n\n\n\n\n\n\nlead_data")
    sales_person_data = {}

    for row in lead_data:
        if row["sales_person_name"] not in sales_person_data:
            holidays = get_employee_holidays(row["employee_id"], filters)
            leaves = get_employee_leaves(row["employee_id"], filters)
            
            sales_person_data[row["sales_person_name"]] = {
                "sales_person_name": row["sales_person_name"],
                "employee_full_name": row["employee_full_name"],
                "designation": row["designation"],
                "daily_lead_target": row["daily_lead_target"],
                "from_date": row["from_date"],
                "to_date": row["to_date"],
                "day_leads": {},
                "holidays": holidays,
                "leaves": leaves,
                "total_lead_count": 0  # Initialize total lead count
            }

        day_key = f"day_{row['day']}"
        sales_person_data[row["sales_person_name"]]["day_leads"][day_key] = row["lead_count"]
        
        # Add to total lead count
        sales_person_data[row["sales_person_name"]]["total_lead_count"] += row["lead_count"]

    final_data = []
    total_counts = {f"day_{day}": 0 for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1)}
    total_counts["month_total"] = 0  # Initialize month total

    for person, data in sales_person_data.items():
        row_data = {
            "sales_person_name": person,
            "employee_full_name": data['employee_full_name'],
            "designation": data['designation'],
            "month_total": data['total_lead_count'],  # Add month total to the row data
        }

        for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
            day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
            day_key = f"day_{day}"
            lead_count = data["day_leads"].get(day_key, 0)
            daily_target = data['daily_lead_target']
            from_date = data['from_date']
            to_date = data['to_date']

            # Check for holiday status
            holiday_status = next((h['status'] for h in data["holidays"] if h["holiday_date"] == day_date), None)
            # Check for leave status
            leave_status = next((l['leave_type'] for l in data["leaves"] if l["leave_date"] == day_date), None)

            if holiday_status == "WO":
                row_data[day_key] = '<span style="color: orange;">WO</span>'
            elif holiday_status == "HO":
                row_data[day_key] = '<span style="color: blue;">HO</span>'
            elif leave_status:
                row_data[day_key] = f'<span style="color: purple;">Leave</span>'  # Different color for leave
            else:
                if daily_target is None:  # Check if there is no daily target
                    if lead_count > 0:
                        row_data[day_key] = f'<span style="color: green;">{lead_count}</span>'  # Just show lead count
                    else:
                        row_data[day_key] = "N/A"  # No leads created
                else:
                    # Existing logic for when there is a target
                    if from_date and to_date and from_date <= day_date <= to_date:
                        if lead_count >= daily_target:
                            row_data[day_key] = f'<span style="color: green;">{lead_count}/{daily_target}</span>'
                        else:
                            row_data[day_key] = f'<span style="color: red;">{lead_count}/{daily_target}</span>'
                    else:
                        row_data[day_key] = "N/A"
        
        final_data.append(row_data)

        # Update total counts
        for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
            total_counts[f"day_{day}"] += data["day_leads"].get(f"day_{day}", 0)
        total_counts["month_total"] += data['total_lead_count']

    # Create and append the total row
    total_row = {
        "sales_person_name": "Total",
        "employee_full_name": "",
        "designation": "",
        "month_total": total_counts["month_total"],
    }

    for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
        day_key = f"day_{day}"
        total_row[day_key] = total_counts[day_key]

    final_data.append(total_row)  # Append the total row

    return final_data




def check_parent_sales_person(sales_person_name):
    # This function returns a list of sales persons under the given sales_person
    if not sales_person_name:
        return []
    
    # Query to get child sales persons (team members) under the parent sales person
    team_members = frappe.db.sql("""
        SELECT name 
        FROM `tabSales Person` 
        WHERE parent_sales_person = %(sales_person_name)s
    """, {"sales_person_name": sales_person_name}, as_dict=1)
    print("\n\n\n\n\n\n\n\n\n\n",team_members)
    
    # Include the parent sales person in the list as well
    team_members.append({"name": sales_person_name})
    
    return team_members



def check_parent_sales_person(sales_person_name):
    # This function returns a list of sales persons under the given sales_person
    if not sales_person_name:
        return []

    team_members = []

    def fetch_team_members(parent_name):
        # Query to get child sales persons (team members) under the parent sales person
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
