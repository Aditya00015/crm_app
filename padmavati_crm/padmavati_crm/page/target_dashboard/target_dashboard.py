import frappe
from frappe.utils import (
    add_days,
    get_first_day_of_the_week,
    get_last_day_of_week,
    get_last_day,
    get_first_day,
    today,
    nowdate,
)
from frappe import _
from datetime import datetime, timedelta
import calendar


# ************ Fetching Sales Person Target Allocation which has Read Permissions **************** #
@frappe.whitelist()
def get_sales_person_target_allocations():
    try:
        # Fetching the list of Sales Person Target Allocations
        allocations = frappe.get_all(
            "Sales Person Target Allocation",
            fields=["name"],
        )

        valid_allocations = []

        for allocation in allocations:
            # Checking if the user has permission to read
            if frappe.has_permission(
                "Sales Person Target Allocation", doc=allocation.name
            ):
                allocation_data = frappe.get_doc(
                    "Sales Person Target Allocation", allocation.name
                )

                if frappe.has_permission("Employee", doc=allocation.employee):
                    valid_allocations.append(allocation_data)
                else:
                    frappe.msgprint(
                        _("You don't have permission to access Employee: {0}").format(
                            allocation.employee
                        )
                    )

        return valid_allocations
    except frappe.PermissionError:
        frappe.throw(
            _("You don't have permission to access some of the linked records.")
        )


# *-*-*--*-*-*-**-*-*--*-*-*-* LEAD LOGIC *-*-*--*-*-*-**-*-*--*-*-*-* #
# ************ Fetching Lead Records Based On Sales Person **************** #
@frappe.whitelist()
def get_leads_records_based_on_sales_person():
    try:
        # Fetching the lead records
        lead_records = frappe.get_list(
            "Lead", filters=[["lead_owner", "=", frappe.session.user]], fields=["*"]
        )
        return lead_records
    except Exception as e:
        frappe.throw(e)


# ************ Fetching Todays Lead Records **************** #
@frappe.whitelist()
def get_daily_lead_records_count():
    try:
        # Fetching the count of lead records created today
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [today() + " 00:00:00", today() + " 23:59:59"],
                ],
            ],
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(e)


# ************ Fetching Yesterdays Lead Records **************** #
@frappe.whitelist()
def get_yesterday_lead_records_count():
    try:
        # Get the date for yesterday
        yesterday = add_days(today(), -1)

        # Fetching the count of lead records created yesterday
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [yesterday + " 00:00:00", yesterday + " 23:59:59"],
                ],
            ],
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(e)


# ************ Fetching This Weeks Lead Records **************** #
@frappe.whitelist()
def get_this_weeks_lead_records_count():
    try:
        # Helper function to get the start of the current week (Monday)
        def get_first_day_of_the_week(date):
            start = date - timedelta(days=date.weekday())  # Monday
            return start.strftime("%Y-%m-%d")

        # Helper function to get the end of the current week (Sunday)
        def get_last_day_of_the_week(date):
            end = date + timedelta(days=(6 - date.weekday()))  # Sunday
            return end.strftime("%Y-%m-%d")

        today = datetime.now()
        start_of_week = get_first_day_of_the_week(today)
        end_of_week = get_last_day_of_the_week(today)

        # Fetching the count of lead records created this week
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_week, end_of_week],
                ],
            ],
            fields=["*"],
        )

        return lead_count
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Last Weeks Lead Records **************** #
@frappe.whitelist()
def get_last_weeks_lead_records_count():
    try:
        # Helper function to get the start of the previous week (Monday)
        def get_first_day_of_last_week(date):
            last_week_start = date - timedelta(
                days=date.weekday() + 7
            )  # Monday of last week
            return last_week_start.strftime("%Y-%m-%d")

        # Helper function to get the end of the previous week (Sunday)
        def get_last_day_of_last_week(date):
            last_week_end = date - timedelta(
                days=date.weekday() + 1
            )  # Sunday of last week
            return last_week_end.strftime("%Y-%m-%d")

        today = datetime.now()
        start_of_last_week = get_first_day_of_last_week(today)
        end_of_last_week = get_last_day_of_last_week(today)

        # Fetching the count of lead records created last week
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_last_week + " 00:00:00", end_of_last_week + " 23:59:59"],
                ],
            ],
            fields=["*"],
        )

        return lead_count
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching This Months Lead Records **************** #
@frappe.whitelist()
def get_this_months_lead_records_count():
    try:
        # Get the first day of the current week (Monday)
        start_of_week = get_first_day(today())
        # Get the last day of the current week (Sunday)
        end_of_week = get_last_day(today())

        # Fetching the count of lead records created this week
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_week, end_of_week],
                ],
            ],
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Last Months Lead Records **************** #
@frappe.whitelist()
def get_last_months_lead_records_count():
    try:
        # Helper function to get the first day of last month
        def get_first_day_of_last_month(today):
            first_day_of_current_month = today.replace(day=1)
            last_month_end = first_day_of_current_month - timedelta(days=1)
            return last_month_end.replace(day=1).strftime("%Y-%m-%d")

        # Helper function to get the last day of last month
        def get_last_day_of_last_month(today):
            first_day_of_current_month = today.replace(day=1)
            last_month_end = first_day_of_current_month - timedelta(days=1)
            return last_month_end.strftime("%Y-%m-%d")

        today = datetime.now()
        start_of_last_month = get_first_day_of_last_month(today)
        end_of_last_month = get_last_day_of_last_month(today)

        # Fetching the count of lead records created last month
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [
                        start_of_last_month + " 00:00:00",
                        end_of_last_month + " 23:59:59",
                    ],
                ],
            ],
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(str(e))


# ************ Defining the Current Quarter **************** #
def get_current_quarter_start_end():
    """Utility function to get the start and end dates of the current quarter."""
    current_date = today()
    # Define quarter start and end months
    quarters = {1: (1, 3), 2: (4, 6), 3: (7, 9), 4: (10, 12)}

    # Determine current quarter
    month = int(current_date.split("-")[1])
    quarter = (month - 1) // 3 + 1
    start_month, end_month = quarters[quarter]

    # Get start and end dates of the quarter
    start_date = f"{current_date.split('-')[0]}-{start_month:02d}-01"
    end_date = f"{get_last_day(f'{end_month:02d}-01')}"

    return start_date, end_date


# ************ Fetching This Quarters Lead Records **************** #
@frappe.whitelist()
def get_this_quarters_lead_records_count():
    try:
        start_of_quarter, end_of_quarter = get_current_quarter_start_end()

        # Fetching the count of lead records created this quarter
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_quarter, end_of_quarter],
                ],
            ],
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching This Years Lead Records **************** #
@frappe.whitelist()
def get_this_years_lead_records_count():
    # Get the current year
    current_year = datetime.now().year

    # Define the start and end of the current year
    start_of_year = f"{current_year}-01-01"
    end_of_year = f"{current_year}-12-31"

    # Query to count leads created within the current year
    lead_count = frappe.db.get_list(
        "Lead",
        filters=[
            ["lead_owner", "=", frappe.session.user],
            [
                "creation",
                "between",
                [start_of_year, end_of_year],
            ],
        ],
        fields=["*"],
    )
    return lead_count


# ************ Fetching Last Years Lead Records **************** #
@frappe.whitelist()
def get_last_years_lead_records_count():
    try:
        # Get the previous year
        last_year = datetime.now().year - 1

        # Define the start and end of the previous year
        start_of_last_year = f"{last_year}-01-01"
        end_of_last_year = f"{last_year}-12-31"

        # Query to count leads created within the last year
        lead_count = frappe.db.get_list(
            "Lead",
            filters=[
                ["lead_owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_last_year + " 00:00:00", end_of_last_year + " 23:59:59"],
                ],
            ],
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Lead Records Based on Dates **************** #
@frappe.whitelist()
def filter_leads_by_date(from_date, to_date):
    from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    to_date = datetime.strptime(to_date, "%Y-%m-%d").date()

    # Query to filter leads based on the date range
    leads = frappe.get_list(
        "Lead",
        filters=[
            ["owner", "=", frappe.session.user],
            ["creation", "between", [from_date, to_date]],
        ],
        fields=["*"],
    )

    return leads


# *-*-*--*-*-*-**-*-*--*-*-*-* SALES ORDER LOGIC *-*-*--*-*-*-**-*-*--*-*-*-* #
# ************ Fetching Sales Order Records Based on Sales Person **************** #
@frappe.whitelist()
def get_sales_order_records_based_on_sales_person():
    all_records = []
    try:
        # Fetching the lead records
        sales_order_records = frappe.get_list(
            "Sales Order", filters=[["owner", "=", frappe.session.user]], fields=["*"]
        )
        for records in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", records, fields=["*"])
            all_records.append(single_so_record)
        return all_records
    except Exception as e:
        frappe.throw(e)


# ************ Fetching Todays Sales Order Records **************** #
@frappe.whitelist()
def get_daily_sales_order_records_count():
    all_records = []
    try:
        # Fetching the sales order records for today
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [today() + " 00:00:00", today() + " 23:59:59"],
                ],
            ],
            fields=["name"],
        )

        # Loop through the results and fetch the full document for each sales order
        for record in sales_order_records:
            single_so_record = frappe.get_doc(
                "Sales Order", record["name"]
            )  # Get the Sales Order by name/ID
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Yesterdays Sales Order Records **************** #
@frappe.whitelist()
def get_yesterdays_sales_order_records_count():
    all_records = []
    try:
        # Get yesterday's date
        yesterday = datetime.now() - timedelta(days=1)
        start_of_yesterday = yesterday.strftime("%Y-%m-%d") + " 00:00:00"
        end_of_yesterday = yesterday.strftime("%Y-%m-%d") + " 23:59:59"

        # Fetching sales order records for yesterday
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_yesterday, end_of_yesterday],
                ],
            ],
            fields=["name"],
        )

        # Loop through the results and fetch the full document for each sales order
        for record in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", record["name"])
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Last Weeks Sales Order Records **************** #
@frappe.whitelist()
def get_last_weeks_sales_order_records_count():
    all_records = []
    try:
        # Helper function to get the first day of the previous week (Monday)
        def get_first_day_of_last_week(date):
            return date - timedelta(days=date.weekday() + 7)  # Last week's Monday

        # Helper function to get the last day of the previous week (Sunday)
        def get_last_day_of_last_week(date):
            return date - timedelta(days=date.weekday() + 1)  # Last week's Sunday

        today = datetime.now()
        start_of_last_week = get_first_day_of_last_week(today).strftime("%Y-%m-%d")
        end_of_last_week = get_last_day_of_last_week(today).strftime("%Y-%m-%d")

        # Fetching sales order records for last week
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_last_week + " 00:00:00", end_of_last_week + " 23:59:59"],
                ],
            ],
            fields=["name"],
        )

        for record in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", record["name"])
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching This Weeks Sales Order Records **************** #
@frappe.whitelist()
def get_this_weeks_sales_order_records_count():
    all_records = []
    try:
        # Helper function to get the first day of the current week (Monday)
        def get_first_day_of_this_week(date):
            return date - timedelta(days=date.weekday())  # This week's Monday

        # Helper function to get the last day of the current week (Sunday)
        def get_last_day_of_this_week(date):
            return date + timedelta(days=(6 - date.weekday()))  # This week's Sunday

        today = datetime.now()
        start_of_week = get_first_day_of_this_week(today).strftime("%Y-%m-%d")
        end_of_week = get_last_day_of_this_week(today).strftime("%Y-%m-%d")

        # Fetching sales order records for this week
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_week + " 00:00:00", end_of_week + " 23:59:59"],
                ],
            ],
            fields=["name"],
        )

        for record in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", record["name"])
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching This Months Sales Order Records **************** #
@frappe.whitelist()
def get_this_months_sales_order_records_count():
    all_records = []
    try:
        today = datetime.now()
        start_of_month = today.replace(day=1).strftime("%Y-%m-%d")
        end_of_month = today.strftime("%Y-%m-%d")

        # Fetching sales order records for this month
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_month + " 00:00:00", end_of_month + " 23:59:59"],
                ],
            ],
            fields=["name"],
        )

        for record in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", record["name"])
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Last Months Sales Order Records **************** #
@frappe.whitelist()
def get_last_months_sales_order_records_count():
    all_records = []
    try:
        today = datetime.now()
        start_of_current_month = today.replace(day=1)
        last_day_of_last_month = start_of_current_month - timedelta(days=1)
        start_of_last_month = last_day_of_last_month.replace(day=1).strftime("%Y-%m-%d")
        end_of_last_month = last_day_of_last_month.strftime("%Y-%m-%d")

        # Fetching sales order records for last month
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [
                        start_of_last_month + " 00:00:00",
                        end_of_last_month + " 23:59:59",
                    ],
                ],
            ],
            fields=["name"],
        )

        for record in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", record["name"])
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching This Years Sales Order Records **************** #
@frappe.whitelist()
def get_this_years_sales_order_records_count():
    all_records = []
    try:
        current_year = datetime.now().year
        start_of_year = f"{current_year}-01-01"
        end_of_year = datetime.now().strftime("%Y-%m-%d")

        # Fetching sales order records for this year
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_year + " 00:00:00", end_of_year + " 23:59:59"],
                ],
            ],
            fields=["name"],
        )

        for record in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", record["name"])
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Last Years Sales Order Records **************** #
@frappe.whitelist()
def get_last_years_sales_order_records_count():
    all_records = []
    try:
        last_year = datetime.now().year - 1
        start_of_last_year = f"{last_year}-01-01"
        end_of_last_year = f"{last_year}-12-31"

        # Fetching sales order records for last year
        sales_order_records = frappe.get_list(
            "Sales Order",
            filters=[
                ["owner", "=", frappe.session.user],
                [
                    "creation",
                    "between",
                    [start_of_last_year + " 00:00:00", end_of_last_year + " 23:59:59"],
                ],
            ],
            fields=["name"],
        )

        for record in sales_order_records:
            single_so_record = frappe.get_doc("Sales Order", record["name"])
            all_records.append(single_so_record)

        return all_records
    except Exception as e:
        frappe.throw(str(e))


# ************ Fetching Sales Order Records Based on Dates **************** #
@frappe.whitelist()
def filter_sales_order_by_date(from_date, to_date):
    all_records = []
    from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    to_date = datetime.strptime(to_date, "%Y-%m-%d").date()

    # Query to filter leads based on the date range
    sales_order_records = frappe.get_list(
        "Sales Order",
        filters=[
            ["owner", "=", frappe.session.user],
            ["creation", "between", [from_date, to_date]],
        ],
        fields=["name"],
    )
    for record in sales_order_records:
        single_record = frappe.get_doc("Sales Order", record["name"])
        all_records.append(single_record)

    return all_records


# *-*-*--*-*-*-**-*-*--*-*-*-* Hierarchy LOGIC *-*-*--*-*-*-**-*-*--*-*-*-* #
# ************ Fetching Sub Sales Person Details  **************** #
from datetime import datetime
import frappe
from frappe.utils import nowdate

@frappe.whitelist()
def get_sub_sales_person_list():
    final_result = []

    # Get current user's employee record
    employee_record = frappe.get_list(
        "Employee",
        filters={"user_id": frappe.session.user, "status": "Active"},
        fields=["name"],
    )

    if not employee_record:
        return final_result  # Return empty if no employee record found

    # Get the sales person name for the employee
    sales_person_name = frappe.get_list(
        "Sales Person",
        filters={"employee": employee_record[0].name},
        fields=["name"],
    )

    if not sales_person_name:
        return final_result  # Return empty if no sales person record found

    # Get sub-sales persons under the sales person
    sub_sales_person_list = frappe.get_list(
        "Sales Person",
        filters={"parent_sales_person": sales_person_name[0].name},
        fields=["name", "employee"],
    )

    # Extract user IDs for the sub-sales persons
    employee_user_ids = []
    for employee in sub_sales_person_list:
        emp_record = frappe.get_doc("Employee", employee.employee)
        employee_user_ids.append(emp_record.user_id)

    # Count the number of leads for each user_id
    lead_counts = {}
    for user_id in employee_user_ids:
        lead_count = frappe.db.count("Lead", filters={"lead_owner": user_id})
        lead_counts[user_id] = lead_count

    # Today's date as datetime.date object
    today = datetime.strptime(nowdate(), "%Y-%m-%d").date()

    # Iterate over each sub-sales person
    for sales_person in sub_sales_person_list:
        emp_record = frappe.get_doc("Employee", sales_person.employee)
        user_id = emp_record.user_id

        # Initialize the result for the current sales person
        person_data = {
            "sales_person": sales_person.name,
            "daily_lead_target": None,
            "items": [],
            "lead_count": lead_counts.get(user_id, 0),  # Get the lead count for this user
            "sales_orders": [],  # To store sales orders and quantities
        }

        # Get Sales Person Target Allocation records
        sales_target_allocations = frappe.get_list(
            "Sales Person Target Allocation",
            filters={"employee_id": sales_person.employee},
            fields=["name"],  # Fetch the name of the target allocation document
        )

        for allocation in sales_target_allocations:
            # Get the Sales Person Target Allocation document
            single_record = frappe.get_doc(
                "Sales Person Target Allocation", allocation.name
            )

            # Check lead_summary child table
            for summary in single_record.lead_summary:
                # Convert week_start and week_end to datetime.date if they are strings
                week_start = summary.week_start
                week_end = summary.week_end
                if isinstance(week_start, str):
                    week_start = datetime.strptime(week_start, "%Y-%m-%d").date()
                if isinstance(week_end, str):
                    week_end = datetime.strptime(week_end, "%Y-%m-%d").date()

                if week_start <= today <= week_end:
                    person_data["daily_lead_target"] = summary.daily_lead_target

            # Check target_quantity_summary child table
            for summary in single_record.target_quantity_summary:
                # Convert week_start and week_end to datetime.date if they are strings
                week_start = summary.week_start
                week_end = summary.week_end
                if isinstance(week_start, str):
                    week_start = datetime.strptime(week_start, "%Y-%m-%d").date()
                if isinstance(week_end, str):
                    week_end = datetime.strptime(week_end, "%Y-%m-%d").date()

                if week_start <= today <= week_end:
                    person_data["items"].append(
                        {
                            "item_group": summary.item_group,
                            "daily_quantity_target": summary.daily_quantity_target,
                        }
                    )

        # Fetch Sales Orders for the current user
        sales_orders = frappe.get_list(
            "Sales Order",
            filters={"owner": user_id},
            fields=["name"],  # Fetch Sales Order names
        )

        for order in sales_orders:
            # Fetch full Sales Order document to access items table
            order_doc = frappe.get_doc("Sales Order", order.name)
            for item in order_doc.items:
                # Find matching item_group in target allocation
                matching_target = next(
                    (t for t in person_data["items"] if t["item_group"] == item.item_group), 
                    None
                )
                if matching_target:
                    person_data["sales_orders"].append(
                        {
                            "sales_order": order.name,
                            "item_group": item.item_group,
                            "quantity": item.qty,
                        }
                    )

        # Append the result for the current sales person to the final result
        if person_data["daily_lead_target"] is not None or person_data["items"] or person_data["sales_orders"]:
            final_result.append(person_data)

    return final_result
