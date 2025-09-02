# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt




import frappe
from frappe.utils import now_datetime
# import frappe
from frappe.model.document import Document
import frappe
from frappe.utils import getdate, add_days

class IncentiveSetup(Document):
	pass





@frappe.whitelist()
def generate_incentives(incentive_setup):
    """Run as background job to create Sales Incentive entries"""
    # frappe.enqueue(_generate_incentives, incentive_setup=incentive_setup, queue="long")
    _generate_incentives(incentive_setup)

def _generate_incentives(incentive_setup):
    setup = frappe.get_doc("Incentive Setup", incentive_setup)

    # Get all enabled sales persons
    sales_persons = frappe.get_all("Sales Person", filters={"enabled": 1}, fields=["name", "employee"])

    for sp in sales_persons:
        # Fetch employee doc (if linked)
        if not sp.employee:
            continue

        emp_territory = frappe.db.get_value("Employee", sp.employee, "custom_territory")

        # ✅ Skip if territory doesn't match Incentive Setup
        if emp_territory != setup.territory:
            continue

        # Check if already exists
        exists = frappe.db.exists(
            "Sales Incentive",
            {
                "reference_incentive": setup.name,
                "sales_person": sp.name,
                "period_from": setup.period_from,
                "period_to": setup.period_to,
            },
        )
        if exists:
            continue

        # 🔎 Get Target Assignment for this sales person & period
        ta = frappe.get_all(
            "Target Assignment",
            filters={
                "sales_person_id": sp.name,
                "fromdate": ["<=", setup.period_to],
                "to_date": [">=", setup.period_from]
            },
            fields=["name", "fromdate", "to_date", "holiday_list", "including_sundays", "working_on_holidays"]
        )

        achieved_amount = 0
        if ta:
            ta_doc = frappe.get_doc("Target Assignment", ta[0].name)
            working_days = get_working_days(
                ta_doc.fromdate, ta_doc.to_date,
                ta_doc.holiday_list,
                ta_doc.including_sundays,
                ta_doc.working_on_holidays
            )

            # Sum target_amounts from child table
            for row in ta_doc.daily_item_target:
                achieved_amount += (row.target_amount * working_days)

        # ✅ Create Sales Incentive
        doc = frappe.new_doc("Sales Incentive")
        doc.reference_incentive = setup.name
        doc.sales_person = sp.name
        doc.period_from = setup.period_from
        doc.period_to = setup.period_to
        doc.territory = setup.territory
        doc.target_amount = achieved_amount
        doc.achievement = 0
        doc.incentive_amount = 0
        doc.insert(ignore_permissions=True)

    frappe.db.commit()

    
def get_working_days(start_date, end_date, holiday_list, include_sundays=False, include_holidays=False):
    days = 0
    holidays = []

    if holiday_list and not include_holidays:
        holidays = frappe.get_all(
            "Holiday",
            filters={"parent": holiday_list, "holiday_date": ["between", [start_date, end_date]]},
            pluck="holiday_date"
        )

    d = getdate(start_date)
    while d <= getdate(end_date):
        is_sunday = d.weekday() == 6
        if (is_sunday and not include_sundays) or (d in holidays and not include_holidays):
            pass
        else:
            days += 1
        d = add_days(d, 1)

    return days


# def calculate_incentive(setup, achieved_amount):
#     incentive_value = 0
#     for slab in setup.incentive_slabs:
#         if slab.from_amount <= achieved_amount <= slab.to_amount:
#             incentive_value = slab.incentive_value
#     return incentive_value
