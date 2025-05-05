import frappe
from frappe.utils import get_datetime

def execute(filters=None):
    columns, data = get_columns(), get_data(filters)
    return columns, data

def get_columns():
    return [
        {"label": "Sales Person", "fieldname": "sales_person", "fieldtype": "Link", "options": "Sales Person", "width": 150},
        {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
        {"label": "Designation", "fieldname": "designation", "fieldtype": "Data", "width": 150},
        {"label": "Employee Name", "fieldname": "full_name", "fieldtype": "Data", "width": 150},
        {"label": "Lead Count", "fieldname": "lead_count", "fieldtype": "Int", "width": 150},
        {"label": "Order Count", "fieldname": "order_count", "fieldtype": "Int", "width": 150},
        {"label": "Order Conversion Percentage", "fieldname": "conversion_percentage", "fieldtype": "Float", "width": 150}
    ]

def get_data(filters):
    from_date = filters.get("from_date")
    to_date = filters.get("to_date")
    sales_person = filters.get("sales_person")
    designation = filters.get("designation")
    team_details = filters.get("team_details")

    sales_persons = [sales_person] if sales_person else []

    if team_details and sales_person:
        team_members = check_parent_sales_person(sales_person)
        sales_persons = [member["name"] for member in team_members]

    query = """
        SELECT 
            l.custom_sales_person AS sales_person,
            COUNT(l.name) AS lead_count,
            sp.employee AS sales_person_name,
            e.designation as designation,
            e.employee_name AS full_name,
            SUM(CASE WHEN so.name IS NOT NULL THEN 1 ELSE 0 END) AS order_count,
            -- Calculate the conversion percentage (order_count / lead_count)
            CASE 
                WHEN COUNT(l.name) = 0 THEN 0 
                ELSE (SUM(CASE WHEN so.name IS NOT NULL THEN 1 ELSE 0 END) / COUNT(l.name)) * 100
            END AS conversion_percentage
        FROM 
            `tabLead` l
        LEFT JOIN 
            `tabCustomer` c ON c.customer_name = l.company_name
        LEFT JOIN
            `tabSales Order` so ON so.customer_name = c.customer_name
        LEFT JOIN
            `tabSales Person` sp ON sp.name = l.custom_sales_person
        LEFT JOIN
            `tabEmployee` e ON e.name = sp.employee
        WHERE 
            l.custom_sales_person IS NOT NULL
            AND l.creation >= %s
            AND l.creation <= %s
    """
    
    query_args = [from_date, to_date]

    if sales_persons:
        placeholders = ", ".join(["%s"] * len(sales_persons))
        query += f" AND l.custom_sales_person IN ({placeholders})"
        query_args.extend(sales_persons)
    
    if designation:
        query += " AND e.designation = %s"
        query_args.append(designation)
    
    query += " GROUP BY l.custom_sales_person"

    data = frappe.db.sql(query, tuple(query_args), as_dict=True)
    
    total_lead_count = sum(row.get('lead_count', 0) for row in data)
    total_order_count = sum(row.get('order_count', 0) for row in data)
    total_conversion_percentage = (
        sum(row.get('conversion_percentage', 0) for row in data) / len(data)
        if data else 0
    )
    
    total_row = {
        'sales_person': 'Total',
        'sales_person_name': '',
        'designation': '',
        'full_name': '',
        'lead_count': total_lead_count,
        'order_count': total_order_count,
        'conversion_percentage': total_conversion_percentage
    }
    
    data.append(total_row)
    
    return data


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
