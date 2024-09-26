import frappe
from frappe.utils import getdate, add_to_date, get_first_day, get_last_day
from datetime import timedelta


def get_quarter_dates(date):
    """Returns the start and end dates of the quarter for the given date"""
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
    today = getdate()
    first_day_of_month = get_first_day(today)
    last_day_of_month = get_last_day(today)
    week_start = today - timedelta(days=today.weekday())  # Start of this week
    week_end = week_start + timedelta(days=6)  # End of this week
    quarter_start, quarter_end = get_quarter_dates(today)
    year_start = f"{today.year}-01-01"
    year_end = f"{today.year}-12-31"

    date_filter = filters.get("date") if filters else "Daily"
    sales_person = filters.get("sales_person") if filters else None

    # Define columns based on the date filter
    if date_filter == "This Week":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Link",
                "width": 150,
                "options": "Sales Person",
            },
            {
                "label": "Week Start Date",
                "fieldname": "week_start",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Week End Date",
                "fieldname": "week_end",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Link",
                "width": 150,
                "options": "Item Group",
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Link",
                "width": 150,
                "options": "UOM",
            },
            {
                "label": "Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        sql_query = """
            SELECT
                sp.name AS sales_person_name,
                cl.week_start AS week_start,
                cl.week_end AS week_end,
                cl.item_group AS item_group,
                cl.uom AS uom,
                cl.target AS target,
                IFNULL(SUM(
                    CASE 
                        WHEN so_item.uom = cl.uom THEN so_item.qty
                        ELSE so_item.qty / COALESCE((
                            SELECT conversion_factor 
                            FROM `tabUOM Conversion Detail`
                            WHERE parent = so_item.item_code AND uom = cl.uom
                        ), 1)
                    END
                ), 0) AS target_achieved
            FROM
                `tabSales Person` sp
            JOIN
                `tabWeekly Item Target Table` cl ON sp.name = cl.parent
            LEFT JOIN
                `tabSales Order` so ON DATE(so.creation) BETWEEN %s AND %s
            LEFT JOIN
                `tabSales Order Item` so_item ON so.name = so_item.parent
            LEFT JOIN
                `tabSales Team` st ON so.name = st.parent
            LEFT JOIN
                `tabItem` item ON so_item.item_code = item.name
            WHERE
                st.sales_person = sp.name
                AND cl.item_group = item.item_group
                AND cl.week_start BETWEEN %s AND %s
                AND cl.week_end BETWEEN %s AND %s
            GROUP BY
                sp.name, cl.week_start, cl.week_end, cl.item_group, cl.uom
        """
        params = (week_start, week_end, week_start, week_end, week_start, week_end)

    elif date_filter == "This Month":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Link",
                "width": 150,
                "options": "Sales Person",
            },
            {
                "label": "Month Start Date",
                "fieldname": "month_start",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Month End Date",
                "fieldname": "month_end",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Link",
                "width": 150,
                "options": "Item Group",
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Link",
                "width": 150,
                "options": "UOM",
            },
            {
                "label": "Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        sql_query = """
					SELECT
			sp.name AS sales_person_name,
			cl.month_start_date AS month_start,
			cl.month_end_date AS month_end,
			cl.item_group AS item_group,
			cl.uom AS uom,
			cl.target AS target,
			IFNULL(SUM(
				CASE 
					WHEN so_item.uom = cl.uom THEN so_item.qty
					ELSE so_item.qty / COALESCE((
						SELECT conversion_factor 
						FROM `tabUOM Conversion Detail`
						WHERE parent = so_item.item_code AND uom = cl.uom
					), 1)
				END
			), 0) AS target_achieved
		FROM
			`tabSales Person` sp
		JOIN
			`tabMonthly Item Target Table` cl ON sp.name = cl.parent
		LEFT JOIN
			`tabSales Order` so ON DATE(so.creation) BETWEEN %s AND %s
		LEFT JOIN
			`tabSales Order Item` so_item ON so.name = so_item.parent
		LEFT JOIN
			`tabSales Team` st ON so.name = st.parent
		LEFT JOIN
			`tabItem` item ON so_item.item_code = item.name
		WHERE
			st.sales_person = sp.name
			AND cl.item_group = item.item_group
			AND cl.month_start_date <= %s
			AND cl.month_end_date >= %s
		GROUP BY
			sp.name, cl.month_start_date, cl.month_end_date, cl.item_group, cl.uom
        """
        params = (
            first_day_of_month,
            last_day_of_month,
            last_day_of_month,
            first_day_of_month,
        )

    elif date_filter == "This Quarter":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Link",
                "width": 150,
                "options": "Sales Person",
            },
            {
                "label": "Quarter Start Date",
                "fieldname": "quarter_start_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Quarter End Date",
                "fieldname": "quarter_end_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Link",
                "width": 150,
                "options": "Item Group",
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Link",
                "width": 150,
                "options": "UOM",
            },
            {
                "label": "Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        sql_query = """
           SELECT
				sp.name AS sales_person_name,
				cl.quarter_start_date AS quarter_start_date,
				cl.quarter_end_date AS quarter_end_date,
				cl.uom AS uom,
				cl.target AS target,
				IFNULL(SUM(
					CASE 
						WHEN so_item.uom = cl.uom THEN so_item.qty
						ELSE so_item.qty / COALESCE((
							SELECT conversion_factor 
							FROM `tabUOM Conversion Detail`
							WHERE parent = so_item.item_code AND uom = cl.uom
						), 1)
					END
				), 0) AS target_achieved
			FROM
				`tabSales Person` sp
			JOIN
				`tabQuarterly Item Target Table` cl ON sp.name = cl.parent
			LEFT JOIN
				`tabSales Order` so ON DATE(so.creation) BETWEEN %s AND %s
			LEFT JOIN
				`tabSales Order Item` so_item ON so.name = so_item.parent
			LEFT JOIN
				`tabSales Team` st ON so.name = st.parent
			LEFT JOIN
				`tabItem` item ON so_item.item_code = item.name
			WHERE
				st.sales_person = sp.name
				AND cl.item_group = item.item_group
				AND cl.quarter_start_date <= %s
				AND cl.quarter_end_date >= %s
			GROUP BY
				sp.name, cl.quarter_start_date, cl.quarter_end_date, cl.item_group, cl.uom
        """
        params = (
            quarter_start,  # %s for the start date of the quarter
            quarter_end,  # %s for the end date of the quarter
            quarter_end,  # %s for the comparison with quarter_end_date
            quarter_start,  # %s for the comparison with quarter_start_date
        )

    elif date_filter == "This Year":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Link",
                "width": 150,
                "options": "Sales Person",
            },
            {
                "label": "Year Start Date",
                "fieldname": "year_start_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Year End Date",
                "fieldname": "year_end_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Link",
                "width": 150,
                "options": "Item Group",
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Link",
                "width": 150,
                "options": "UOM",
            },
            {
                "label": "Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        sql_query = """
            SELECT
				sp.name AS sales_person_name,
				cl.year_start_date AS year_start_date,
				cl.year_end_date AS year_end_date,
				cl.item_group AS item_group,
				cl.uom AS uom,
				cl.target AS target,
				IFNULL(SUM(
					CASE 
						WHEN so_item.uom = cl.uom THEN so_item.qty
						ELSE so_item.qty / COALESCE((
							SELECT conversion_factor 
							FROM `tabUOM Conversion Detail`
							WHERE parent = so_item.item_code AND uom = cl.uom
						), 1)
					END
				), 0) AS target_achieved
			FROM
				`tabSales Person` sp
			JOIN
				`tabYearly Item Target Table` cl ON sp.name = cl.parent
			LEFT JOIN
				`tabSales Order` so ON DATE(so.creation) BETWEEN %s AND %s
			LEFT JOIN
				`tabSales Order Item` so_item ON so.name = so_item.parent
			LEFT JOIN
				`tabSales Team` st ON so.name = st.parent
			LEFT JOIN
				`tabItem` item ON so_item.item_code = item.name
			WHERE
				st.sales_person = sp.name
				AND cl.item_group = item.item_group
				AND cl.year_start_date <= %s
				AND cl.year_end_date >= %s
			GROUP BY
				sp.name, cl.year_start_date, cl.year_end_date, cl.item_group, cl.uom

        """
        params = (
            year_start,  # %s for the start date of the year
            year_end,  # %s for the end date of the year
            year_start,  # %s for the comparison with year_start_date
            year_end,  # %s for the comparison with year_end_date
        )

    else:  # Handle Daily or other filters
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Link",
                "width": 150,
                "options": "Sales Person",
            },
            {"label": "Date", "fieldname": "date", "fieldtype": "Date", "width": 150},
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Link",
                "width": 150,
                "options": "Item Group",
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Link",
                "width": 150,
                "options": "UOM",
            },
            {
                "label": "Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        sql_query = """
            SELECT
                sp.name AS sales_person_name,
                cl.date AS date,
                cl.item_group AS item_group,
                cl.uom AS uom,
                cl.target AS target,
                IFNULL(SUM(
                    CASE 
                        WHEN so_item.uom = cl.uom THEN so_item.qty
                        ELSE so_item.qty / COALESCE((
                            SELECT conversion_factor 
                            FROM `tabUOM Conversion Detail`
                            WHERE parent = so_item.item_code AND uom = cl.uom
                        ), 1)
                    END
                ), 0) AS target_achieved
            FROM
                `tabSales Person` sp
            JOIN
                `tabDaily Item Group Target` cl ON sp.name = cl.parent
            LEFT JOIN
                `tabSales Order` so ON DATE(so.creation) = %s
            LEFT JOIN
                `tabSales Order Item` so_item ON so.name = so_item.parent
            LEFT JOIN
                `tabSales Team` st ON so.name = st.parent
            LEFT JOIN
                `tabItem` item ON so_item.item_code = item.name
            WHERE
                st.sales_person = sp.name
                AND cl.item_group = item.item_group
                AND cl.date = %s
            GROUP BY
                sp.name, cl.date, cl.item_group, cl.uom
        """
        params = (today, today)

    if sales_person:
        sql_query += " AND sp.name = %s"
        params += (sales_person,)

    data = frappe.db.sql(sql_query, params, as_dict=True)

    for row in data:
        allocated_target = float(row.get("target", 0))
        target_achieved = float(row.get("target_achieved", 0))

        # Conditional formatting for Target Achieved with HTML
        if allocated_target <= target_achieved:
            row["target_achieved"] = (
                f'<p style="color: green;">{target_achieved:.2f}</p>'
            )
        else:
            row["target_achieved"] = f'<p style="color: red;">{target_achieved:.2f}</p>'

    return columns, data
