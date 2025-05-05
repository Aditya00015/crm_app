import frappe
from frappe.utils import today

def execute(filters=None):
    # Get the current date
    today_date = today()

    # SQL Query with filtering between target dates
    query = """
        SELECT 
            sp.name AS sales_person_name, 
            dlt.to, 
            dlt.date AS lead_target_date,
            dlt.target AS lead_target_value,
            digt.date AS item_group_start_date,
            digt.to_date AS item_group_end_date,
            digt.target AS daily_item_target
        FROM 
            `tabSales Person` sp
        JOIN 
            `tabDaily Lead Target` dlt ON sp.name = dlt.parent
        JOIN 
            `tabDaily Item Group Target` digt ON sp.name = digt.parent
        WHERE 
            sp.name = %(sales_person_name)s
            AND %(today)s BETWEEN dlt.date AND dlt.to
            AND %(today)s BETWEEN digt.date AND digt.to_date
    """

    data = frappe.db.sql(query, {
        "sales_person_name": filters.get("sales_person_name", "Mini"),
        "today": today_date
    }, as_dict=True)

    # Define the columns for the report
    columns = [
        {"label": "Sales Person", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
        {"label": "Lead Target Date", "fieldname": "lead_target_date", "fieldtype": "Date", "width": 120},
        {"label": "Lead Target", "fieldname": "lead_target_value", "fieldtype": "Int", "width": 120},
        {"label": "Item Group Start Date", "fieldname": "item_group_start_date", "fieldtype": "Date", "width": 120},
        {"label": "Item Group End Date", "fieldname": "item_group_end_date", "fieldtype": "Date", "width": 120},
        {"label": "Daily Item Target", "fieldname": "daily_item_target", "fieldtype": "Int", "width": 120},
    ]

    return columns, data
