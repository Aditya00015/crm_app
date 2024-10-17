# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

# import frappe
import calendar
from frappe.utils import getdate
import frappe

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
        {"label": "Sales Person", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
    ]

    for day in range(1, month_days + 1):
        day_date = getdate(f"{filters['year']}-{filters['month']}-{day}")
        weekday_name = day_date.strftime('%a') 
        columns.append({
            "label": f"{day} {weekday_name}",
            "fieldname": f"day_{day}",
            "fieldtype": "Int",
            "width": 80
        })
    
    return columns

def get_data(filters):
    query = """
        SELECT 
            sp.name AS sales_person_name, 
            emp.name AS employee_id, 
            l.name AS lead_name,
            dlt.target AS daily_lead_target,
            dlt.date AS from_date,
            dlt.to AS to_date,
            DAY(l.creation) AS day, 
            COUNT(l.name) AS lead_count
        FROM `tabSales Person` sp
        JOIN `tabEmployee` emp ON sp.employee = emp.name
        JOIN `tabLead` l ON l.custom_sales_person = sp.name
        LEFT JOIN `tabDaily Lead Target` dlt ON dlt.parent = sp.name
        WHERE MONTH(l.creation) = %(month)s AND YEAR(l.creation) = %(year)s
    """
    
    conditions = []
    if filters.get('sales_person'):
        conditions.append("sp.name = %(sales_person)s")
    
    if filters.get('company'):
        conditions.append("l.company = %(company)s")

    if conditions:
        query += " AND " + " AND ".join(conditions)
    
    query += " GROUP BY sp.name, DAY(l.creation)"

    lead_data = frappe.db.sql(query, filters, as_dict=1)
    
    sales_person_data = {}
    
    # Loop through the results and collect lead counts and targets
    for row in lead_data:
        if row['sales_person_name'] not in sales_person_data:
            sales_person_data[row['sales_person_name']] = {
                "sales_person_name": row['sales_person_name'],
                "daily_lead_target": row['daily_lead_target'],  # Initialize daily target
                "day_leads": {}  # To store leads by day
            }
        
        # Store the lead count for the specific day
        day_key = f"day_{row['day']}"
        sales_person_data[row['sales_person_name']]["day_leads"][day_key] = row['lead_count']
    
    # Prepare final output
    final_data = []
    for person, data in sales_person_data.items():
        row_data = {"sales_person_name": person}
        
        # Iterate through the month days to populate lead/target
        for day in range(1, calendar.monthrange(filters['year'], filters['month'])[1] + 1):
            day_key = f"day_{day}"
            lead_count = data["day_leads"].get(day_key, 0)  # Get lead count, default to 0
            daily_target = data['daily_lead_target'] if data['daily_lead_target'] is not None else 0  # Use 0 if no target
            
            # Format as lead/target
            row_data[day_key] = f"{lead_count}/{daily_target}" if daily_target > 0 else f"{lead_count}/0"  # Avoid division by zero
            print(row_data)
        final_data.append(row_data)
    print(final_data)
    
    return final_data
