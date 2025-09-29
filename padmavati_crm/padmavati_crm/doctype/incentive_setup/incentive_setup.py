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

    # ✅ Get all territories under the Incentive Setup territory (including parent)
    territories = get_child_territories(setup.territory)

    for terr in territories:
        # 🚨 If this is a child setup, remove incentives created earlier by parent for this same territory
        cleanup_parent_incentives(setup, terr)

        # 🚨 Check if there exists another Incentive Setup that is more specific for this territory
        other_setup_exists = frappe.db.exists(
            "Incentive Setup",
            {
                "territory": terr,
                "period_from": setup.period_from,
                "period_to": setup.period_to,
                "name": ["!=", setup.name],  # exclude current one
            },
        )
        if other_setup_exists:
            continue  # skip parent creating duplicates if child exists

        # Get manager of this territory
        territory_manager = frappe.db.get_value("Territory", terr, "territory_manager")
        if not territory_manager:
            continue  # skip if no manager

        # Get sales persons for this manager
        sales_persons = frappe.get_all(
            "Sales Person",
            filters={"enabled": 1, "name": territory_manager},
            fields=["name", "employee"],
        )

        for sp in sales_persons:
            if not sp.employee:
                continue

            # ✅ Check if Sales Incentive already exists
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

            # 🔎 Fetch Target Assignment
            ta = frappe.get_all(
                "Target Assignment",
                filters={
                    "sales_person_id": sp.name,
                    "fromdate": ["<=", setup.period_to],
                    "to_date": [">=", setup.period_from],
                },
                fields=["name", "fromdate", "to_date", "holiday_list", "including_sundays", "working_on_holidays"],
            )

            achieved_amount = 0
            if ta:
                ta_doc = frappe.get_doc("Target Assignment", ta[0].name)
                working_days = get_working_days(
                    ta_doc.fromdate, ta_doc.to_date,
                    ta_doc.holiday_list,
                    ta_doc.including_sundays,
                    ta_doc.working_on_holidays,
                )
                for row in ta_doc.daily_item_target:
                    achieved_amount += (row.target_amount * working_days)

            # ✅ Create Sales Incentive
            doc = frappe.new_doc("Sales Incentive")
            doc.reference_incentive = setup.name
            doc.sales_person = sp.name
            doc.period_from = setup.period_from
            doc.period_to = setup.period_to
            doc.territory = terr
            doc.territory_manager = territory_manager
            doc.target_amount = achieved_amount
            doc.achievement = 0
            doc.incentive_amount = 0
            doc.insert(ignore_permissions=True)

    frappe.db.commit()


def get_child_territories(parent_territory):
    """Return list of all child territories under parent_territory including parent itself"""
    territories = [parent_territory]
    children = frappe.get_all("Territory", filters={"parent_territory": parent_territory}, pluck="name")
    for child in children:
        territories.extend(get_child_territories(child))
    return territories


def cleanup_parent_incentives(setup, territory):
    """
    Remove incentives created by parent setup when child setup overrides it.
    Only removes records for this same territory & period.
    """
    # Find all sales incentives for this territory & period that belong to *other* setups
    old_incentives = frappe.get_all(
        "Sales Incentive",
        filters={
            "territory": territory,
            "period_from": setup.period_from,
            "period_to": setup.period_to,
            "reference_incentive": ["!=", setup.name],
        },
        pluck="name",
    )
    for si in old_incentives:
        frappe.delete_doc("Sales Incentive", si, force=True)


    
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
