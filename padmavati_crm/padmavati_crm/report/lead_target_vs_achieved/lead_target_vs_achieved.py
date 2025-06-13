
import frappe
from frappe.utils import today, getdate, date_diff
from datetime import timedelta

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data

def get_columns():
    return [
        {
            'label': 'Sales Person',
            'fieldname': 'custom_sales_person',
            'fieldtype': 'Link',
            'options': 'Sales Person'
        },
        {
            'label': 'Employee ID',
            'fieldname': 'employee',
            'fieldtype': 'Link',
            'width': 150,
            'options': 'Employee'
        },
        {
            'label': 'Designation',
            'fieldname': 'designation',
            'fieldtype': 'Data',
            'width': 150
        },
        {
            'label': 'Daily Target',
            'fieldname': 'daily_lead_target',
            'fieldtype': 'Data',
            'width': 200
        },
        {
            'label': 'Lead Count',
            'fieldname': 'lead_count',
            'fieldtype': 'Int',
            'width': 150
        },
    ]
def get_data(filters):
    from_date = getdate(filters.get("from_date", today()))
    toDate = getdate(filters.get("to_date", today()))
    sales_person = filters.get('sales_person')
    include_team = filters.get('team_details', False)

    sales_persons = []

    if include_team and sales_person:
        team_sales_persons = check_parent_sales_person(sales_person)
        team_sales_persons = [sp['name'] for sp in team_sales_persons]
        sales_persons = [sales_person] + team_sales_persons
    elif sales_person and not include_team:
        sales_persons = [sales_person]

    if not sales_persons:
        sales_persons = ['']

    try:
        placeholders = ', '.join(['%s'] * len(sales_persons))

        query = f"""
            SELECT 
                sp.name AS custom_sales_person, 
                sp.employee AS employee,
                sp.custom_employee_designation AS designation,
                ta.fromdate AS from_date,
                ta.to_date AS to_date,
                ta.including_sundays,
                ta.working_on_holidays,
                ta.holiday_list,
                ta.daily_lead_target
            FROM 
                `tabSales Person` sp
            LEFT JOIN 
                `tabTarget Assignment` ta 
                ON sp.name = ta.sales_person_id
            WHERE 
                sp.name IN ({placeholders})
            ORDER BY 
                sp.name
        """

        result = frappe.db.sql(query, tuple(sales_persons), as_dict=True)

        adjusted_data = []
        for row in result:
            if row["from_date"] is None or row["to_date"] is None:
                adjusted_data.append(row)
            elif row["from_date"] <= toDate and row["to_date"] >= from_date:
                adjusted_data.append(row)

        final_data = []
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

            final_data.append({
                "custom_sales_person": row["custom_sales_person"],
                "employee": row["employee"],
                "designation": row["designation"],
                "daily_lead_target": (int(row["daily_lead_target"]) or 0) * days,
                "lead_count": frappe.db.count(
                    "Lead",
                    filters={
                        "custom_sales_person": row["custom_sales_person"],
                        "creation": ["between", [from_date, toDate]]
                    }
                )
            })

        return final_data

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


# Get the Team Members of a Sales Person
def check_parent_sales_person(sales_person_name):
    sales_person_name_employee = frappe.db.get_value("Sales Person", sales_person_name, "employee")
    team_members = []
    subordinates = frappe.get_list(
        "Sales Person",
        filters={"employee": ["descendants of", sales_person_name_employee]},
        fields=["name"],
    )
    for sub in subordinates:
        team_members.append(sub)
    return team_members