import frappe
from frappe.utils import getdate, add_to_date, get_first_day, get_last_day
from datetime import timedelta

def get_quarter_dates(date):
    """ Returns the start and end dates of the quarter for the given date """
    year = date.year
    month = date.month
    
    if month in [1, 2, 3]:
        quarter_start = f"{year}-01-01"
        quarter_end = f"{year}-03-31"
    elif month in [4, 5, 6]:
        quarter_start = f"{year}-04-01"
        quarter_end = f"{year}-06-30"
    elif month in [7, 8, 9]:
        quarter_start = f"{year}-07-01"
        quarter_end = f"{year}-09-30"
    else:  # month in [10, 11, 12]
        quarter_start = f"{year}-10-01"
        quarter_end = f"{year}-12-31"
    
    return quarter_start, quarter_end

def execute(filters=None):
    # Get current date and week/month/quarter/year information
    today = getdate()
    first_day_of_month = get_first_day(today)
    last_day_of_month = get_last_day(today)
    week_start = today - timedelta(days=today.weekday())  # Start of this week
    week_end = week_start + timedelta(days=6)  # End of this week
    quarter_start, quarter_end = get_quarter_dates(today)
    year_start = f"{today.year}-01-01"
    year_end = f"{today.year}-12-31"
    
    date_filter = filters.get('date') if filters else "Daily"
    sales_person = filters.get('sales_person') if filters else None

    # Define columns based on the date filter
    if date_filter == "This Week":
        columns = [
            {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
            {"label": "Week Start Date", "fieldname": "week_start", "fieldtype": "Date", "width": 150},
            {"label": "Week End Date", "fieldname": "week_end", "fieldtype": "Date", "width": 150},
            {"label": "Lead Target", "fieldname": "target", "fieldtype": "Data", "width": 150},
            {"label": "Lead Target Achieved", "fieldname": "target_achieved", "fieldtype": "Data", "width": 150}
        ]

        sql_query = """
            SELECT
                sp.name AS sales_person_name,
                wlt.week_start AS week_start,
                wlt.week_end AS week_end,
                wlt.target AS target,
                (SELECT COUNT(*)
                FROM `tabLead` l
                WHERE l.custom_sales_person = sp.name
                AND DATE(l.creation) BETWEEN wlt.week_start AND wlt.week_end) AS target_achieved
            FROM
                `tabSales Person` sp
            JOIN
                `tabWeekly Lead Target` wlt
            ON
                sp.name = wlt.parent
            WHERE
                wlt.week_start <= %s AND wlt.week_end >= %s
        """
        params = (week_end, week_start)

    
    elif date_filter == "This Month":
        columns = [
            {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
            {"label": "Month Start Date", "fieldname": "month_start", "fieldtype": "Date", "width": 150},
            {"label": "Month End Date", "fieldname": "month_end", "fieldtype": "Date", "width": 150},
            {"label": "Lead Target", "fieldname": "target", "fieldtype": "Data", "width": 150},
            {"label": "Lead Target Achieved", "fieldname": "target_achieved", "fieldtype": "Data", "width": 150}
        ]

        sql_query = """
            SELECT
                sp.name AS sales_person_name,
                wlt.month_start AS month_start,
                wlt.month_end AS month_end,
                wlt.target AS target,
                (SELECT COUNT(*)
                FROM `tabLead` l
                WHERE l.custom_sales_person = sp.name
                AND DATE(l.creation) BETWEEN wlt.month_start AND wlt.month_end) AS target_achieved
            FROM
                `tabSales Person` sp
            JOIN
                `tabMonthly Lead Target` wlt
            ON
                sp.name = wlt.parent
            WHERE
                wlt.month_start <= %s AND wlt.month_end >= %s
        """
        params = (last_day_of_month, first_day_of_month)

    
    elif date_filter == "This Quarter":
        columns = [
            {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
            {"label": "Quarter Start Date", "fieldname": "quarter_start_date", "fieldtype": "Date", "width": 150},
            {"label": "Quarter End Date", "fieldname": "quarter_end_date", "fieldtype": "Date", "width": 150},
            {"label": "Lead Target", "fieldname": "target", "fieldtype": "Data", "width": 150},
            {"label": "Lead Target Achieved", "fieldname": "target_achieved", "fieldtype": "Data", "width": 150}
        ]

        sql_query = """
            SELECT
                sp.name AS sales_person_name,
                wlt.quarter_start_date AS quarter_start_date,
                wlt.quarter_end_date AS quarter_end_date,
                wlt.target AS target,
                (SELECT COUNT(*)
                FROM `tabLead` l
                WHERE l.custom_sales_person = sp.name
                AND DATE(l.creation) BETWEEN wlt.quarter_start_date AND wlt.quarter_end_date) AS target_achieved
            FROM
                `tabSales Person` sp
            JOIN
                `tabQuarterly Lead Target` wlt
            ON
                sp.name = wlt.parent
            WHERE
                wlt.quarter_start_date <= %s AND wlt.quarter_end_date >= %s
        """
        params = (quarter_end, quarter_start)

    
    elif date_filter == "This Year":
        columns = [
            {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
            {"label": "Year Start Date", "fieldname": "year_start_date", "fieldtype": "Date", "width": 150},
            {"label": "Year End Date", "fieldname": "year_end_date", "fieldtype": "Date", "width": 150},
            {"label": "Lead Target", "fieldname": "target", "fieldtype": "Data", "width": 150},
            {"label": "Lead Target Achieved", "fieldname": "target_achieved", "fieldtype": "Data", "width": 150}
        ]

        sql_query = """
            SELECT
                sp.name AS sales_person_name,
                wlt.year_start_date AS year_start_date,
                wlt.year_end_date AS year_end_date,
                wlt.target AS target,
                (SELECT COUNT(*)
                FROM `tabLead` l
                WHERE l.custom_sales_person = sp.name
                AND DATE(l.creation) BETWEEN wlt.year_start_date AND wlt.year_end_date) AS target_achieved
            FROM
                `tabSales Person` sp
            JOIN
                `tabYearly Lead Target` wlt
            ON
                sp.name = wlt.parent
            WHERE
                wlt.year_start_date <= %s AND wlt.year_end_date >= %s
        """
        params = (year_end, year_start)


    
    else:  # Handle Daily or other filters
        columns = [
            {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
            {"label": "Date", "fieldname": "date", "fieldtype": "Date", "width": 150},
            {"label": "Lead Target", "fieldname": "target", "fieldtype": "Data", "width": 150},
            {"label": "Lead Target Achieved", "fieldname": "target_achieved", "fieldtype": "Data", "width": 150}
        ]
        
        sql_query = """
            SELECT
                sp.name AS sales_person_name,
                cl.date AS date,
                cl.target AS target,
                (SELECT COUNT(*)
                FROM `tabLead` l
                WHERE l.custom_sales_person = sp.name
                AND DATE(l.creation) = cl.date) AS target_achieved
            FROM
                `tabSales Person` sp
            JOIN
                `tabDaily Lead Target` cl
            ON
                sp.name = cl.parent
            WHERE
                cl.date = %s
        """
        params = (today,)

    
    if sales_person:
        sql_query += " AND sp.name = %s"
        params += (sales_person,)
    
    data = frappe.db.sql(sql_query, params, as_dict=True)

    for row in data:
        allocated_target = float(row.get("target", 0))
        target_achieved = float(row.get("target_achieved", 0))

        # Conditional formatting for Target Achieved with icons
        if allocated_target <= target_achieved:
            row["target_achieved"] = f'<p style="color: green;">{target_achieved}</p>' 
        else:
            row["target_achieved"] = f'<p style="color: red;">{target_achieved}</p>'

    
    return columns, data
