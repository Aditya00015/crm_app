import frappe
from frappe.utils import getdate, get_first_day, get_last_day, add_to_date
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
    else:
        quarter_start = f"{year}-10-01"
        quarter_end = f"{year}-12-31"

    return quarter_start, quarter_end


def execute(filters=None):
    today = getdate()
    today_str = today.strftime("%Y-%m-%d")
    first_day_of_month = get_first_day(today)
    last_day_of_month = get_last_day(today)
    from_date = filters.get("from_date")
    to_date = filters.get("to_date")
    item_group = filters.get("item_group")
    # week_start = today - timedelta(days=today.weekday())
    # week_end = week_start + timedelta(days=6)
    quarter_start, quarter_end = get_quarter_dates(today)
    year_start = f"{today.year}-01-01"
    year_end = f"{today.year}-12-31"

    date_filter = filters.get("date") if filters else "Daily"
    selected_sales_person = filters.get("sales_person") if filters else None

    total_lead_target = 0
    total_target_archieved = 0

    sales_persons = frappe.get_list(
        "Sales Person", filters={"enabled": 1}, fields=["name", "is_group"]
    )
    sales_person_data = {person["name"]: person["is_group"] for person in sales_persons}

    # print("week_end",week_end)
    # print("week_start",week_start)
    if date_filter == "This Week":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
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
                "label": "Lead Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Lead Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        today_str = frappe.utils.today()

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        data = frappe.get_all(
            "Weekly Lead Target",
            filters={
                "week_start": ["<=", today_str],
                "week_end": [">=", today_str],
                "parent": ["in", sales_person_names],  # Filter by sales person name
            },
            fields=["parent as sales_person_name", "week_start", "week_end", "target"],
        )

        for row in data:
            row["target_achieved"] = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": row["sales_person_name"],
                    "creation": [
                        "between",
                        [row["week_start"], row["week_end"]],
                    ],
                },
            )

            total_lead_target += row.get("target", 0)
            total_target_archieved += row.get("target_achieved", 0)

        if len(data) > 1:
            total_row = {
                "sales_person_name": "<b>Total Lead Target</b>",
                "quarter_start_date": "",
                "quarter_end_date": "",
                "target": f"{total_lead_target}",
                "target_achieved": f"{total_target_archieved}",
            }

            # Append the total row to the data
            data.append(total_row)

    elif date_filter == "This Month":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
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
                "label": "Lead Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Lead Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        data = frappe.get_all(
            "Monthly Lead Target",
            filters={
                "month_start": ["=", first_day_of_month],
                "month_end": ["=", last_day_of_month],
                "parent": ["in", sales_person_names],
            },
            fields=[
                "parent as sales_person_name",
                "month_start",
                "month_end",
                "target",
            ],
        )

        for row in data:
            row["target_achieved"] = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": row["sales_person_name"],
                    "creation": ["between", [row["month_start"], row["month_end"]]],
                },
            )

            total_lead_target += row.get("target", 0)
            total_target_archieved += row.get("target_achieved", 0)

        if len(data) > 1:
            total_row = {
                "sales_person_name": "<b>Total Lead Target</b>",
                "quarter_start_date": "",
                "quarter_end_date": "",
                "target": f"{total_lead_target}",
                "target_achieved": f"{total_target_archieved}",
            }

            # Append the total row to the data
            data.append(total_row)

    elif date_filter == "This Quarter":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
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
                "label": "Lead Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Lead Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        data = frappe.get_all(
            "Quarterly Lead Target",
            filters={
                "quarter_start_date": ["=", quarter_start],
                "quarter_end_date": ["=", quarter_end],
                "parent": ["in", sales_person_names],
            },
            fields=[
                "parent as sales_person_name",
                "quarter_start_date",
                "quarter_end_date",
                "target",
            ],
        )

        for row in data:
            row["target_achieved"] = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": row["sales_person_name"],
                    "creation": [
                        "between",
                        [row["quarter_start_date"], row["quarter_end_date"]],
                    ],
                },
            )

            total_lead_target += row.get("target", 0)
            total_target_archieved += row.get("target_achieved", 0)

        if len(data) > 1:
            total_row = {
                "sales_person_name": "<b>Total Lead Target</b>",
                "quarter_start_date": "",
                "quarter_end_date": "",
                "target": f"{total_lead_target}",
                "target_achieved": f"{total_target_archieved}",
            }

            # Append the total row to the data
            data.append(total_row)

    elif date_filter == "This Year":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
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
                "label": "Lead Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Lead Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        print("Filtered Sales Person Names:", sales_person_names)

        data = frappe.get_all(
            "Quarterly Lead Target",
            filters={
                "quarter_start_date": ["<=", year_end],
                "quarter_end_date": [">=", year_start],
                "parent": ["in", sales_person_names],
            },
            fields=[
                "parent as sales_person_name",
                "quarter_start_date",
                "quarter_end_date",
                "target",
            ],
        )

        total_lead_target = 0
        total_target_archieved = 0

        for row in data:
            row["target_achieved"] = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": row["sales_person_name"],
                    "creation": [
                        "between",
                        [row["quarter_start_date"], row["quarter_end_date"]],
                    ],
                },
            )
            # Sum the lead targets
            total_lead_target += row.get("target", 0)
            total_target_archieved += row.get("target_achieved", 0)

        # Add a final row for the total lead target
        total_row = {
            "sales_person_name": "<b>Total Lead Target</b>",
            "quarter_start_date": "",
            "quarter_end_date": "",
            "target": f"{total_lead_target}",
            "target_achieved": f"{total_target_archieved}",
        }

        # Append the total row to the data
        data.append(total_row)

    else:  
        # Checking if custom date range is provided
        if from_date and to_date:
            # Custom date range
            start_of_day = f"{from_date} 00:00:00"
            end_of_day = f"{to_date} 23:59:59"
        else:
            # "Today" case (default behavior)
            start_of_day = f"{today_str} 00:00:00"
            end_of_day = f"{today_str} 23:59:59"

        print("start_of_day", start_of_day)
        print("end_of_day", end_of_day)

        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
            },
            {"label": "Date", "fieldname": "date", "fieldtype": "Date", "width": 150},
            {
                "label": "Lead Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Lead Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        # Filter sales persons
        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:
                sales_person_names = [selected_sales_person]
        else:
            sales_person_names = list(sales_person_data.keys())

        print("Filtered Sales Person Names:", sales_person_names)

        # Adjusting filters for the 'Daily Lead Target' doctype based on the date range
        if from_date and to_date:
            # Custom date range filtering
            data = frappe.get_all(
                "Daily Lead Target",
                filters={
                    "parent": ["in", sales_person_names],
                    "date": ["between", [from_date, to_date]],
                },
                fields=["parent as sales_person_name", "date", "to", "target"],
            )
        else:
            # "Today" case filtering
            data = frappe.get_all(
                "Daily Lead Target",
                filters={
                    "parent": ["in", sales_person_names],
                    "date": today_str,
                },
                fields=["parent as sales_person_name", "date", "to", "target"],
            )

        print("data", data)

        # Loop through data and calculate lead targets achieved
        for row in data:
            row["target_achieved"] = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": row["sales_person_name"],
                    "creation": [
                        "between",
                        [start_of_day, end_of_day],
                    ],
                },
            )

            # Use today_str for "Today" filter, else use the actual date for custom range
            row["date"] = today_str if not (from_date and to_date) else row["date"]

            print("TAGET \n\n\n\n\n\n\n", row.get("target", 0))

            total_lead_target += row.get("target", 0)
            total_target_archieved += row.get("target_achieved", 0)

        print("data",data)    

        # Adding the total row if multiple sales persons are filtered
        if len(data) > 1:
            total_row = {
                "sales_person_name": "<b>Total Lead Target</b>",
                "quarter_start_date": "",
                "quarter_end_date": "",
                "target": f"{total_lead_target}",
                "target_achieved": f"{total_target_archieved}",
            }

            # Append the total row to the data
            data.append(total_row)

        # Data ready to be returned or rendered

    # Apply formatting for target achieved
    for row in data:
        allocated_target = float(row.get("target", 0))
        target_achieved = float(row.get("target_achieved", 0))

        if allocated_target <= target_achieved:
            row["target_achieved"] = f'<p style="color: green;">{target_achieved}</p>'
        else:
            row["target_achieved"] = f'<p style="color: red;">{target_achieved}</p>'

    return columns, data


def get_all_child_sales_persons(parent_name):
    """Recursive function to get all child sales persons for a given parent."""
    # Fetch direct children of the parent
    child_sales_persons = frappe.get_list(
        "Sales Person",
        filters={
            "parent_sales_person": parent_name
        },  # Assuming 'parent_sales_person' links to the parent
        fields=["name"],
    )

    # Initialize a list with the direct children
    all_children = [child["name"] for child in child_sales_persons]

    # Recursively get children of each child
    for child in child_sales_persons:
        all_children.extend(get_all_child_sales_persons(child["name"]))

    return all_children


# data_filters = {
#     "date": today_str,
# }

# # Apply filters for sales persons
# if selected_sales_person and selected_sales_person in sales_person_names:
#     data_filters["parent"] = [
#         "in",
#         [selected_sales_person],
#     ]
# else:
#     data_filters["parent"] = [
#         "in",
#         sales_person_names,
#     ]
# data = frappe.get_all(
#     "Daily Lead Target",
#     filters=data_filters,
#     fields=["parent as sales_person_name", "date", "target"],
# )

# print("Fetched Data:", data)

# for row in data:
#     row["target_achieved"] = frappe.db.count(
#         "Lead",
#         {
#             "custom_sales_person": row[
#                 "sales_person_name"
#             ],  # Ensure the matching is done correctly
#             "creation": [
#                 "between",
#                 [start_of_day, end_of_day],
#             ],  # Check creation time within the day
#         },
#     )
