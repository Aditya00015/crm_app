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
        SELECT sp.name AS sales_person_name, DAY(l.creation) AS day, COUNT(l.name) AS lead_count
        FROM `tabSales Person` sp
        JOIN `tabLead` l ON l.custom_sales_person = sp.name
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
    
    for row in lead_data:
        if row['sales_person_name'] not in sales_person_data:
            sales_person_data[row['sales_person_name']] = {"sales_person_name": row['sales_person_name']}
        sales_person_data[row['sales_person_name']][f"day_{row['day']}"] = row['lead_count']
    
    return list(sales_person_data.values())
