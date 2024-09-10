import frappe
from frappe.utils import (
    get_first_day_of_the_week,
    get_last_day_of_week,
    get_last_day,
    get_first_day,
    today,
)
from frappe import _
from datetime import datetime, timedelta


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


@frappe.whitelist()
def get_daily_lead_records_count():
    try:
        # Fetching the count of lead records created today
        lead_count = frappe.db.get_list(
            "Lead",
            filters={
                "creation": ["between", [today() + " 00:00:00", today() + " 23:59:59"]]
            },
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(e)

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
            "Lead", filters={"creation": ["between", [start_of_week, end_of_week]]}, fields=["*"]
        )

        return lead_count
    except Exception as e:
        frappe.throw(str(e))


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
            filters={"creation": ["between", [start_of_week, end_of_week]]},
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(str(e))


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


@frappe.whitelist()
def get_this_quarters_lead_records_count():
    try:
        start_of_quarter, end_of_quarter = get_current_quarter_start_end()

        # Fetching the count of lead records created this quarter
        lead_count = frappe.db.get_list(
            "Lead",
            filters={
                "creation": [
                    "between",
                    [start_of_quarter, end_of_quarter],
                ]
            },
            fields=["*"],
        )
        return lead_count
    except Exception as e:
        frappe.throw(str(e))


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
        filters={
            "creation": [
                "between",
                [start_of_year, end_of_year],
            ]
        },
        fields=["*"],
    )
    return lead_count
