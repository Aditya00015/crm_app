import frappe
from frappe.utils import getdate, get_first_day, get_last_day, add_to_date
from datetime import timedelta
from datetime import datetime
import calendar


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
    # data = frappe.call("silverblue_otp.py.targetNumberCard.get_todays_lead_target")
    # print("\n\n\n\n\n",data)
    today = getdate()
    today_str = today.strftime("%Y-%m-%d")
    first_day_of_month = get_first_day(today)
    last_day_of_month = get_last_day(today)
    # from_date = filters.get("from_date")
    # to_date = filters.get("to_date")
    item_group = filters.get("item_group")
    team_details = filters.get("team_details")

    # week_start = today - timedelta(days=today.weekday())
    # week_end = week_start + timedelta(days=6)
    quarter_start, quarter_end = get_quarter_dates(today)
    year_start = f"{today.year}-01-01"
    year_end = f"{today.year}-12-31"

    date_filter = filters.get("date") if filters else "Daily"
    selected_sales_person = filters.get("sales_person") if filters else None

    # team_details = filters.get("team_details") == 1:
    #     sales_person_list = check_parent_sales_person(filters.get("sales_person"))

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
            "label": "Employee ID",
            "fieldname": "employee_id",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 150,
        },
        {
            "label": "Employee Name",
            "fieldname": "employee_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Employee Designation",
            "fieldname": "designation",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Lead Target",
            "fieldname": "target",
            "fieldtype": "Int",
            "width": 150,
        },
        {
            "label": "Lead Target Achieved",
            "fieldname": "target_achieved",
            "fieldtype": "Int",
            "width": 150,
        },
    ]

        result = []
        logged_in_user = frappe.session.user
        employee_name = frappe.db.get_value("Employee", {"user_id": logged_in_user}, "name")
        
        # Get sales person name based on user role
        sales_person_name = (
            {"name": "Sales Team"} 
            if logged_in_user == "Administrator" 
            else {"name": frappe.db.get_value("Sales Person", {"employee": employee_name}, "name")} if employee_name else None
        )
        
        # Get sales person records
        sales_person_records = frappe.get_list("Sales Person", fields=["name", "employee"])

        # Calculate start and end date for the current week
        start_of_the_week = frappe.db.get_single_value("System Settings", "first_day_of_the_week")
        weekday_index = list(calendar.day_name).index(start_of_the_week)
        today_date = datetime.now().date()
        today_weekday = today_date.weekday()
        days_difference = (today_weekday - weekday_index) % 7
        start_date = today_date - timedelta(days=days_difference)
        this_weeks_dates = [(start_date + timedelta(days=i)) for i in range(7)]
        
        # Loop through each sales person and calculate weekly targets
        for data in sales_person_records:
            sales_person_doc = frappe.get_doc("Sales Person", data["name"])
            holiday_dates = []
            sunday_dates = []
            custom_lead_data = []

            row_data = {
                "sales_person_name": sales_person_doc.name,
                "employee_id": sales_person_doc.employee,
                "employee_name": frappe.db.get_value("Employee", sales_person_doc.employee, "employee_name"),
                "designation": sales_person_doc.custom_employee_designation,
                "target": 0,
                "target_achieved": 0,
            }

            if sales_person_doc.custom_lead:
                for lead in sales_person_doc.custom_lead:
                    custom_lead_data.append({
                        "from_date": lead.date,
                        "to_date": lead.to,
                        "lead_target": lead.target,
                        "including_sundays": lead.including_sundays,
                        "consider_holiday_list": lead.consider_holiday_list,
                    })
                    if lead.holiday_list:
                        holiday_record = frappe.get_doc("Holiday List", lead.holiday_list)
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.append(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.append(dates.get("holiday_date"))
                            
                            # Remove Sundays if not included in the target
                            if lead.including_sundays != 1:
                                this_weeks_dates = [date for date in this_weeks_dates if date not in set(sunday_dates)]
                            
                            # Remove holidays if they need to be considered
                            if lead.consider_holiday_list == 1:
                                this_weeks_dates = [date for date in this_weeks_dates if date not in set(holiday_dates)]
                            
                            # Remove both Sundays and holidays if neither are considered
                            if lead.including_sundays != 1 and lead.consider_holiday_list == 1:
                                this_weeks_dates = [date for date in this_weeks_dates if date not in set(sunday_dates) and date not in set(holiday_dates)]

            # Loop through the filtered dates for the current week
            total_target = 0
            for date in this_weeks_dates:
                if custom_lead_data:
                    for lead in custom_lead_data:
                        from_date = lead["from_date"]
                        to_date = lead["to_date"]
                        if from_date <= date <= to_date:
                            total_target += lead["lead_target"]
                            break

            # Add result to the report
            result.append(row_data)


            # for row in result:
            #     if row["total_target"] <= row["target_achieved"]:
            #         row["target_achieved"] = f'<p style="color: green;">{row["target_achieved"]}</p>'
            #     else:
            #         row["target_achieved"] = f'<p style="color: red;">{row["target_achieved"]}</p>'

            return columns, result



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

        columns = [
        {
            "label": "Sales Person Name",
            "fieldname": "sales_person_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Employee ID",
            "fieldname": "employee_id",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 150,
        },
        {
            "label": "Employee Name",
            "fieldname": "employee_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Employee Designation",
            "fieldname": "designation",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Lead Target",
            "fieldname": "target",
            "fieldtype": "Int",
            "width": 150,
        },
        {
            "label": "Lead Target Achieved",
            "fieldname": "target_achieved",
            "fieldtype": "Int",
            "width": 150,
        },
    ]
    
        
        logged_in_user = frappe.session.user
        employee_name = frappe.db.get_value("Employee", {"user_id": logged_in_user}, "name")
        sales_person_name = (
            "Sales Team" 
            if logged_in_user == "Administrator" 
            else frappe.db.get_value("Sales Person", {"employee": employee_name}, "name") if employee_name else None
        )

        # Initialize result, total target, and other variables for accumulating data
        result = []
        total_target = 0
        today_date = datetime.now().date()
        
        # print("sales_person_list \n\n\n\n\n",sales_person_list)
        sales_person_records = frappe.get_list("Sales Person", fields=["name", "employee", "designation"])

        
    # Columns for the report
    
    # Process each Sales Person and calculate targets for today
    for sales_person in sales_person_records:
        sales_person_doc = frappe.get_doc("Sales Person", sales_person["name"])
        
        # Initialize fields for each row
        row_data = {
            "sales_person_name": sales_person_doc.name,
            "employee_id": sales_person_doc.employee,
            "employee_name": frappe.db.get_value("Employee", sales_person_doc.employee, "employee_name"),
            "designation": sales_person_doc.custom_employee_designation,
            "target": 0,
            "target_achieved": 0,
        }
        
        # Check if the Sales Person has lead targets in custom_lead child table
        if sales_person_doc.custom_lead:
            for lead in sales_person_doc.custom_lead:
                lead_date = lead.date
                lead_to = lead.to
                lead_target = lead.target
                
                # Add to today's target if within the date range
                if lead_date and lead_to and lead_date <= today_date <= lead_to:
                    row_data["target"] += lead_target  
                    total_target += lead_target 
                
        # Calculate the target achieved for today for each sales person
        start_of_day = f"{today_date} 00:00:00"
        end_of_day = f"{today_date} 23:59:59"
        row_data["target_achieved"] = frappe.db.count(
            "Lead",
            {
                "custom_sales_person": sales_person_doc.name,
                "creation": ["between", [start_of_day, end_of_day]],
            }
        )
        
        # Append the row data to result
        result.append(row_data)

    # Add a total row if multiple sales persons are included
    if len(result) > 1:
        total_row = {
            "sales_person_name": "<b>Total Lead Target</b>",
            "employee_id": "",
            "employee_name": "",
            "designation": "",
            "target": total_target,
            "target_achieved": sum(row["target_achieved"] for row in result),
        }
        result.append(total_row)

    # Apply color formatting to target achieved field
    for row in result:
        if row["target"] <= row["target_achieved"]:
            row["target_achieved"] = f'<p style="color: green;">{row["target_achieved"]}</p>'
        else:
            row["target_achieved"] = f'<p style="color: red;">{row["target_achieved"]}</p>'

    # Return the columns and data as a tuple
    return columns, result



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
