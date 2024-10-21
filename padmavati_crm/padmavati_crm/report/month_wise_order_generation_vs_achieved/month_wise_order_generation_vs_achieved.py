import calendar
from frappe.utils import getdate
import frappe


def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)

    return columns, data


def get_columns():
    columns = [
        {
            "label": "Employee Name",
            "fieldname": "employee_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Sales Person",
            "fieldname": "sales_person_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Area Allocation",
            "fieldname": "location_names",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Employee Designation",
            "fieldname": "employee_designation",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Total Target",
            "fieldname": "total_target",
            "fieldtype": "Float",
            "width": 120,
        },
        {
            "label": "Achieved Orders",
            "fieldname": "achieved_orders",
            "fieldtype": "Float",
            "width": 120,
        },
        {
            "label": "Achievement %",
            "fieldname": "achievement_percentage",
            "fieldtype": "Percent",
            "width": 120,
        },
    ]
    return columns


def get_data(filters):
    # Convert month and year to integers
    month = int(filters["month"])
    year = int(filters["year"])

    # Get the total days in the specified month
    total_days_in_month = calendar.monthrange(year, month)[1]

    # Your existing query and logic follow
    query = """
        SELECT 
            sp.name AS sales_person_name, 
            emp.designation AS employee_designation, 
            emp.employee_name AS employee_name,
            digt.target AS daily_lead_target,
            digt.date AS from_date,
            digt.to_date AS to_date,
            GROUP_CONCAT(DISTINCT loc.Location_name SEPARATOR ', ') AS location_names,
            SUM(soitem.qty) AS achieved_orders
        FROM `tabSales Person` sp
        JOIN `tabEmployee` emp ON sp.employee = emp.name
        LEFT JOIN `tabSales Order` so ON so.custom_sales_person = sp.name
        LEFT JOIN `tabSales Order Item` soitem ON soitem.parent = so.name
        LEFT JOIN `tabDaily Item Group Target` digt ON digt.parent = sp.name
        LEFT JOIN `tabLocation List` loc ON loc.sales_person = sp.name
        WHERE MONTH(so.creation) = %(month)s 
        AND YEAR(so.creation) = %(year)s
        GROUP BY sp.name, emp.employee_name, emp.designation, digt.target, digt.date, digt.to_date
    """
    

    lead_data = frappe.db.sql(query, filters, as_dict=1)

    final_data = []

    for row in lead_data:
        from_date = max(getdate(f"{year}-{month}-01"), row["from_date"] or getdate(f"{year}-{month}-01"))

        to_date = min(getdate(f"{year}-{month}-{total_days_in_month}"), row["to_date"] or getdate(f"{year}-{month}-{total_days_in_month}"))



        active_days = (to_date - from_date).days + 1 if to_date >= from_date else 0
        total_target = (row["daily_lead_target"] or 0) * active_days

        achievement_percentage = 0
        if total_target > 0:
            achievement_percentage = (row["achieved_orders"] / total_target) * 100

        final_data.append({
            "employee_name": row["employee_name"],
            "sales_person_name": row["sales_person_name"],
            "employee_designation": row["employee_designation"],
            "location_names": row["location_names"],
            "total_target": total_target,
            "achieved_orders": row["achieved_orders"] or 0,
            "achievement_percentage": achievement_percentage
        })

    return final_data
