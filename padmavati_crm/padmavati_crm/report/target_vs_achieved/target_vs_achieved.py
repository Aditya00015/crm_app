import frappe
from frappe.utils import today, getdate, date_diff
from datetime import timedelta
from collections import defaultdict
from padmavati_crm.padmavati_crm.report.year_order_target_vs_achievement.year_order_target_vs_achievement import check_parent_sales_person


def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data

def get_columns():
    return [
        {
            "label": "Sales Person",
            "fieldname": "custom_sales_person",
            "fieldtype": "Link",
            "width": 400,
            "options": "Sales Person",
        },
        {
            "label": "Employee ID",
            "fieldname": "employee",
            "fieldtype": "Link",
            "width": 200,
            "options": "Employee",
        },
        {
            "label": "Designation",
            "fieldname": "designation",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Category",
            "fieldname": "category",
            "width": 200,
        },
        {
            "label": "Item / Item Group",
            "fieldname": "item",
            "fieldtype": "Data",
            "width": 200,
        },
        {
            "label": "Daily Item Group Target",
            "fieldname": "daily_item_group_target_name",
            "fieldtype": "Data",
            "width": 200,
        },
        {
            "label": "Sales Order Count",
            "fieldname": "sales_order_count",
            "fieldtype": "Int",
            "width": 150,
        },
    ]


def get_data(filters):
    from_date = getdate(filters.get("from_date", today()))
    toDate = getdate(filters.get("to_date", today()))
    sales_person = filters.get("sales_person")
    include_team = filters.get("team_details")
    sales_persons = []
    if include_team and sales_person:
        team_sales_persons = check_parent_sales_person(sales_person)
        team_sales_persons = [sp["name"] for sp in team_sales_persons]
        sales_persons = [sales_person] + team_sales_persons
    elif sales_person and not include_team:
        sales_persons = [sales_person]

    if not sales_persons:
        return []

    try:
        query = """
            SELECT 
                sp.name AS custom_sales_person, 
                sp.employee AS employee,
                sp.custom_employee_designation AS designation,
                ta.fromdate AS from_date,
                ta.to_date AS to_date,
                ta.including_sundays,
                ta.working_on_holidays,
                ta.holiday_list,
                ta.target_based_on,
                sit.target,
                sit.items
            FROM 
                `tabSales Person` sp
            LEFT JOIN 
                `tabTarget Assignment` ta 
                ON sp.name = ta.sales_person_id
            LEFT JOIN
                `tabDaily Item Group Target` sit
                ON ta.name = sit.parent
            WHERE 
                sp.name IN %s
            ORDER BY 
                sp.name
        """
        result = frappe.db.sql(query, (tuple(sales_persons),), as_dict=True)

        adjusted_data = []
        finalData = []
        for row in result:
            if row["from_date"] is None or row["to_date"] is None:
                adjusted_data.append(row)
            elif row["from_date"] <= toDate and row["to_date"] >= from_date:
                adjusted_data.append(row)
        for row in adjusted_data:
            days = 1
            if row.get("from_date") and row.get("to_date"):
                days = getTotalDays(
                    from_date,
                    toDate,
                    row["including_sundays"],
                    row["working_on_holidays"],
                    row["holiday_list"]
                )
            finalData.append({
                "custom_sales_person": row["custom_sales_person"],
                "employee": row["employee"],
                "designation": row["designation"],
                "item_group": row["items"],
                "daily_item_group_target_name": (row["target"] or 0) * days,
                "category": row["target_based_on"],
                "item": row["items"],
                "sales_order_count": get_sales_order_count(
                    row["custom_sales_person"],
                    row["from_date"],
                    row["to_date"],
                    row["target_based_on"],
                    row["items"]
                )
            })
        return finalData

    except Exception as e:
        frappe.log_error(f"SQL Error: {e}", "Target Vs Achieved Report")
    return []



def getTotalDays(
    start_date, end_date, included_sundays, consider_holiday_list, holiday_list
):
    totalDays = 0
    if holiday_list:
        holiday_list_dets =  frappe.get_doc("Holiday List", holiday_list)
        if included_sundays and consider_holiday_list:
            totalDays = date_diff(end_date, start_date) + 1
        elif included_sundays and not consider_holiday_list:
            holidays_to_subtract = 0
            for h in holiday_list_dets.holidays:
                holiday_date = getdate(h.holiday_date)
                if start_date <= holiday_date <= end_date and h.weekly_off == 0:
                    holidays_to_subtract += 1
            totalDays = (date_diff(end_date, start_date) + 1) - holidays_to_subtract
        elif not included_sundays and consider_holiday_list:
            holidays_to_subtract = 0
            for h in holiday_list_dets.holidays:
                holiday_date = getdate(h.holiday_date)
                if start_date <= holiday_date <= end_date and h.weekly_off == 1:
                    holidays_to_subtract += 1
            totalDays = (date_diff(end_date, start_date) + 1) - holidays_to_subtract
        else:
            holidays_to_subtract = 0
            for h in holiday_list_dets.holidays:
                holiday_date = getdate(h.holiday_date)
                if start_date <= holiday_date <= end_date and (h.weekly_off == 1 or h.weekly_off == 0):
                    holidays_to_subtract += 1
            totalDays = (date_diff(end_date, start_date) + 1) - holidays_to_subtract
    return totalDays

# Sales Order Count
def get_sales_order_count(sales_person, from_date, to_date, category, item):
    total_qty = 0
    if not sales_person:
        return 0

    query = """
        SELECT name
        FROM `tabSales Order`
        WHERE custom_sales_person = %s
        AND transaction_date BETWEEN %s AND %s
        AND docstatus = 1
    """
    sales_orders = frappe.db.sql(query, (sales_person, from_date, to_date), as_dict=True)
    for order in sales_orders:
        filters = {"parent": order["name"]}
        if category == "Item Group":
            filters["item_group"] = item
        elif category == "Item":
            filters["item_code"] = item

        qty = frappe.db.get_value(
            "Sales Order Item",
            filters=filters,
            fieldname="SUM(qty)",
        )
        total_qty += qty or 0  
    return total_qty
