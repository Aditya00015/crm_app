import frappe
from frappe.utils import today, getdate, date_diff
from datetime import timedelta

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data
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
            'label': 'Sales Order Count',
            'fieldname': 'sales_order_count',
            'fieldtype': 'Int',
            'width': 150
        },
        {
            'label': 'Daily Target',
            'fieldname': 'daily_item_group_target_name',
            'fieldtype': 'Data',
            'width': 200
        },
    ]

def get_data(filters):
    from_date = getdate(filters.get('from_date', today()))
    to_date = getdate(filters.get('to_date', today()))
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
        query = """
            SELECT 
                sp.name AS custom_sales_person, 
                sp.employee AS employee,
                emp.designation AS designation,
               IFNULL(SUM(soi.qty), 0) AS sales_order_count,
                COALESCE(sit.target, 0) AS daily_item_group_target,
                sit.included_sundays as included_sundays,
                sit.consider_holiday_list as consider_holiday_list,
                MIN(sit.date) AS from_date,
                MAX(sit.to_date) AS to_date
            FROM 
                `tabSales Person` sp
            LEFT JOIN 
                `tabSales Order` so ON sp.name = so.custom_sales_person 
                AND so.transaction_date BETWEEN %s AND %s
            LEFT JOIN 
                `tabDaily Item Group Target` sit ON sp.name = sit.parent
            LEFT JOIN 
                `tabEmployee` emp ON emp.name = sp.employee
            LEFT JOIN `tabSales Order Item` soi ON so.name = soi.parent
            WHERE 
                sp.name IN %s
            GROUP BY 
                sp.name, emp.name, emp.designation, sit.target
            ORDER BY 
                sp.name
        """

        result = frappe.db.sql(query, (from_date, to_date, tuple(sales_persons)), as_dict=True)
        adjusted_data = []
        total_sales_order_count = 0
        total_daily_target = 0

        for row in result:
            target_from_date = getdate(row.get('from_date'))
            target_to_date = getdate(row.get('to_date'))

            overlap_start = target_from_date
            overlap_end = min(to_date, target_to_date)

            if overlap_start <= overlap_end:
                overlap_days = date_diff(overlap_end, overlap_start) + 1
                total_target = row['daily_item_group_target'] * overlap_days

                if not (row['included_sundays'] and row['consider_holiday_list']):
                    holidays = get_employee_holidays(row['employee'], overlap_start, overlap_end, row['included_sundays'], row['consider_holiday_list'])
                    overlap_days -= len(holidays)
                    total_target = row['daily_item_group_target'] * max(overlap_days, 0)

            else:
                total_target = 0

            row['daily_item_group_target_name'] = total_target
            adjusted_data.append(row)

            total_sales_order_count += row.get('sales_order_count', 0)
            total_daily_target += total_target

        total_row = {
            'custom_sales_person': 'Total',
            'employee': '',
            'designation': '',
            'sales_order_count': total_sales_order_count,
            'daily_item_group_target_name': total_daily_target
        }
        adjusted_data.append(total_row)

        return adjusted_data

    except Exception as e:
        frappe.log_error(f"SQL Error: {e}", "Target Vs Achieved Report")

    return []


def get_employee_holidays(employee, start_date, end_date, included_sundays, consider_holiday_list):
    holiday_list = frappe.db.get_value('Employee', employee, 'holiday_list')
    if not holiday_list:
        return []

    week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')

    sql_conditions = """
        SELECT holiday_date
        FROM `tabHoliday`
        WHERE parent = %(holiday_list)s
        AND holiday_date BETWEEN %(start_date)s AND %(end_date)s
    """
    filters = {
        "holiday_list": holiday_list,
        "start_date": start_date,
        "end_date": end_date
    }

    if included_sundays == 1 and consider_holiday_list == 1:
        sql_conditions += " AND (weekly_off = 1 OR weekly_off != 1)"
    elif included_sundays != 1:
        sql_conditions += " AND weekly_off = 1"
    elif consider_holiday_list != 1:
        sql_conditions += " AND weekly_off != 1"

    holidays = frappe.db.sql(sql_conditions, filters, as_dict=True)
    
    return list({getdate(holiday['holiday_date']) for holiday in holidays})


def check_parent_sales_person(sales_person_name):
    if not sales_person_name:
        return []

    team_members = []

    def fetch_subordinates(parent_name):
        subordinates = frappe.get_all('Sales Person', filters={'parent_sales_person': parent_name}, fields=['name'])
        for sub in subordinates:
            team_members.append(sub)
            fetch_subordinates(sub.name)

    fetch_subordinates(sales_person_name)
    return team_members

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
            'label': 'Sales Order Count',
            'fieldname': 'sales_order_count',
            'fieldtype': 'Int',
            'width': 150
        },
        {
            'label': 'Daily Item Group Target',
            'fieldname': 'daily_item_group_target_name',
            'fieldtype': 'Data',
            'width': 200
        },
    ]

def get_data(filters):
    from_date = getdate(filters.get('from_date', today()))
    to_date = getdate(filters.get('to_date', today()))
    sales_person = filters.get('sales_person')
    include_team = filters.get('team_details', True)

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
        query = """
            SELECT 
                sp.name AS custom_sales_person, 
                sp.employee AS employee,
                emp.designation AS designation,
               IFNULL(SUM(soi.qty), 0) AS sales_order_count,
                COALESCE(sit.target, 0) AS daily_item_group_target,
                sit.included_sundays as included_sundays,
                sit.consider_holiday_list as consider_holiday_list,
                MIN(sit.date) AS from_date,
                MAX(sit.to_date) AS to_date
            FROM 
                `tabSales Person` sp
            LEFT JOIN 
                `tabSales Order` so ON sp.name = so.custom_sales_person 
                AND so.transaction_date BETWEEN %s AND %s
            LEFT JOIN 
                `tabDaily Item Group Target` sit ON sp.name = sit.parent
            LEFT JOIN 
                `tabEmployee` emp ON emp.name = sp.employee
            LEFT JOIN `tabSales Order Item` soi ON so.name = soi.parent
            WHERE 
                sp.name IN %s
            GROUP BY 
                sp.name, emp.name, emp.designation, sit.target
            ORDER BY 
                sp.name
        """

        result = frappe.db.sql(query, (from_date, to_date, tuple(sales_persons)), as_dict=True)
        adjusted_data = []

        for row in result:
            target_from_date = getdate(row.get('from_date'))
            target_to_date = getdate(row.get('to_date'))

            overlap_start =  target_from_date
            overlap_end = min(to_date, target_to_date)

            if overlap_start <= overlap_end:
                overlap_days = date_diff(overlap_end, overlap_start) + 1
                total_target = row['daily_item_group_target'] * overlap_days

                if not (row['included_sundays'] and row['consider_holiday_list']):
                    holidays = get_employee_holidays(row['employee'], overlap_start, overlap_end,row['included_sundays'],row['consider_holiday_list'])
                    overlap_days -= len(holidays)
                    total_target = row['daily_item_group_target'] * max(overlap_days, 0)

            else:
                total_target = 0

            row['daily_item_group_target_name'] = total_target
            adjusted_data.append(row)

        return adjusted_data

    except Exception as e:
        frappe.log_error(f"SQL Error: {e}", "Target Vs Achieved Report")

    return []

def get_employee_holidays(employee, start_date, end_date, included_sundays, consider_holiday_list):
    holiday_list = frappe.db.get_value('Employee', employee, 'holiday_list')
    if not holiday_list:
        return []

    week_of = frappe.db.get_value('Holiday List', holiday_list, 'weekly_off')

    sql_conditions = """
        SELECT holiday_date
        FROM `tabHoliday`
        WHERE parent = %(holiday_list)s
        AND holiday_date BETWEEN %(start_date)s AND %(end_date)s
    """
    filters = {
        "holiday_list": holiday_list,
        "start_date": start_date,
        "end_date": end_date
    }

    if included_sundays == 1 and consider_holiday_list == 1:
        sql_conditions += " AND (weekly_off = 1 OR weekly_off != 1)"
    elif included_sundays != 1:
        sql_conditions += " AND weekly_off = 1"
    elif consider_holiday_list != 1:
        sql_conditions += " AND weekly_off != 1"

    holidays = frappe.db.sql(sql_conditions, filters, as_dict=True)
    
    return list({getdate(holiday['holiday_date']) for holiday in holidays})


def check_parent_sales_person(sales_person_name):
    if not sales_person_name:
        return []

    team_members = []

    def fetch_subordinates(parent_name):
        subordinates = frappe.get_all('Sales Person', filters={'parent_sales_person': parent_name}, fields=['name'])
        for sub in subordinates:
            team_members.append(sub)
            fetch_subordinates(sub.name)

    fetch_subordinates(sales_person_name)
    return team_members
