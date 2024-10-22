import frappe
from frappe import _
from frappe import db
from frappe.utils import get_first_day, get_last_day

def execute(filters=None):
    columns = [
        {
            "fieldname": "sales_person_name",
            "label": _("Sales Person Name"),
            "fieldtype": "Data",
            "width": 200
        },
        {
            "fieldname": "employee_designation",
            "label": _("Employee Designation"),
            "fieldtype": "Data",
            "width": 150
        },
        {
            "fieldname": "employee_name",
            "label": _("Employee Name"),
            "fieldtype": "Data",
            "width": 150
        },
        {
            "fieldname": "daily_lead_target",
            "label": _("Daily Lead Target"),
            "fieldtype": "Float",
            "width": 150
        },
        {
            "fieldname": "from_date",
            "label": _("From Date"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "to_date",
            "label": _("To Date"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "location_names",
            "label": _("Location Names"),
            "fieldtype": "Data",
            "width": 250
        },
        {
            "fieldname": "achieved_orders",
            "label": _("Achieved Orders"),
            "fieldtype": "Int",
            "width": 150
        }
    ]

    month = filters.get("month")
    year = filters.get("year")
    sales_person = filters.get("sales_person")
    company = filters.get("company")

    if not month or not year:
        frappe.throw(_("Please select both Month and Year."))

    from_date = get_first_day(f"{year}-{month}")
    to_date = get_last_day(f"{year}-{month}")

    query = """
        SELECT 
    sp.name AS sales_person_name, 
    emp.designation AS employee_designation, 
    emp.employee_name AS employee_name,
    digt.target AS daily_lead_target,
    digt.month_start_date AS from_date,
    digt.month_end_date AS to_date,
    GROUP_CONCAT(DISTINCT loc.Location_name SEPARATOR ', ') AS location_names,
    COALESCE(SUM(soitem.qty / IF(uom.conversion_factor IS NOT NULL, uom.conversion_factor, 1)), 0) AS achieved_orders
    FROM `tabSales Person` sp
    LEFT JOIN `tabEmployee` emp ON sp.employee = emp.name
    LEFT JOIN `tabSales Order` so ON so.custom_sales_person = sp.name 
        AND so.transaction_date BETWEEN %s AND %s
        AND so.company = %s
    LEFT JOIN `tabSales Order Item` soitem ON soitem.parent = so.name
    LEFT JOIN `tabMonthly Item Target Table` digt ON digt.parent = sp.name
    LEFT JOIN `tabLocation List` loc ON loc.sales_person = sp.name
    LEFT JOIN `tabUOM Conversion Detail` uom ON uom.parent = soitem.item_code AND uom.uom = "Box"
    WHERE (sp.name = %s OR %s IS NULL)
    GROUP BY sp.name, emp.designation, emp.employee_name, digt.target, digt.month_start_date, digt.month_end_date
    ORDER BY sp.name;

    """

    data = db.sql(query, (from_date, to_date, company, sales_person, sales_person), as_dict=True)

    return columns, data