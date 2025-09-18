import frappe
from frappe import _
from frappe.utils import today, get_last_day, add_months, getdate
from erpnext.accounts.doctype.loyalty_program.loyalty_program import LoyaltyProgram


class customLoyaltyProgram(LoyaltyProgram):
    def validate(self):
        self.check_overlapping_programs()

    def check_overlapping_programs(self):
        """Ensure no overlapping Loyalty Program date ranges exist"""
        if not (self.from_date and self.to_date):
            return

        if self.customer_territory:
            # Case 1: Check overlap for same territory
            overlapping = frappe.db.sql(
                """
                SELECT name 
                FROM `tabLoyalty Program`
                WHERE name != %s
                  AND customer_territory = %s
                  AND (
                        (from_date <= %s AND to_date >= %s)
                     OR (from_date <= %s AND to_date >= %s)
                     OR (from_date >= %s AND to_date <= %s)
                  )
                """,
                (
                    self.name,
                    self.customer_territory,
                    self.from_date,
                    self.from_date,
                    self.to_date,
                    self.to_date,
                    self.from_date,
                    self.to_date,
                ),
                as_dict=True,
            )

            if overlapping:
                frappe.throw(
                    _(
                        "Loyalty Program {0} already exists for this date range and customer territory {1}."
                    ).format(overlapping[0].name, self.customer_territory)
                )

        else:
            # Case 2: Check overlap only on dates (territory empty)
            overlapping = frappe.db.sql(
                """
                SELECT name 
                FROM `tabLoyalty Program`
                WHERE name != %s
                  AND (
                        (from_date <= %s AND to_date >= %s)
                     OR (from_date <= %s AND to_date >= %s)
                     OR (from_date >= %s AND to_date <= %s)
                  )
                """,
                (
                    self.name,
                    self.from_date,
                    self.from_date,
                    self.to_date,
                    self.to_date,
                    self.from_date,
                    self.to_date,
                ),
                as_dict=True,
            )

            if overlapping:
                frappe.throw(
                    _("Loyalty Program {0} already exists for this date range.").format(
                        overlapping[0].name
                    )
                )


@frappe.whitelist(allow_guest=True)
def loyalty_program_month_end_rollover():
    """On last day of the month, expire old program and assign next month's Loyalty Program"""
    current_date = getdate(today())
    last_day = getdate(get_last_day(current_date))

    if current_date != last_day:
        return "Not last day of the month, skipping rollover."

    # ---- 1. Expire the program that ends today ----
    expiring_programs = frappe.get_all(
        "Loyalty Program",
        filters={"to_date": current_date},
        fields=["name", "custom_status"],
    )

    for prog in expiring_programs:
        frappe.db.set_value("Loyalty Program", prog.name, "custom_status", "Expired")
        frappe.db.set_value("Loyalty Program", prog.name, "auto_opt_in", 0)

    # ---- 2. Find next month's program ----
    next_month_start = add_months(current_date, 1).replace(day=1)
    next_month_end = get_last_day(add_months(current_date, 1))

    upcoming_program = frappe.get_all(
        "Loyalty Program",
        filters={
            "from_date": ["between", [next_month_start, next_month_end]],
        },
        fields=["name", "customer_group", "customer_territory", "custom_status"],
        limit=1,
    )

    if not upcoming_program:
        return "No upcoming Loyalty Program found for next month."

    lp = upcoming_program[0]

    # ---- 3. Mark as ongoing ----
    frappe.db.set_value("Loyalty Program", lp.name, "custom_status", "Ongoing")

    # ---- 4. Assign program to customers ----
    assign_loyalty_to_customers(lp)

    frappe.db.commit()
    return f"✅ Loyalty Program {lp.name} assigned to customers. Previous programs expired."


# @frappe.whitelist()
# def assign_custom_loyalty_now(program_name):
#     """Manually assign selected Loyalty Program to matching customers"""
#     program = frappe.get_doc("Loyalty Program", program_name)

#     # ✅ Check if program is active (today between from_date and to_date)
#     current_date = getdate(today())
#     if not (program.from_date and program.to_date):
#         frappe.throw("This Loyalty Program does not have valid From/To dates")

#     if not (program.from_date <= current_date <= program.to_date):
#         frappe.throw(
#             f"Loyalty Program {program.name} is not active today "
#             f"(Valid from {program.from_date} to {program.to_date})"
#         )

#     # ✅ Apply only to customers matching filters
#     filters = {}
#     if program.customer_group:
#         filters["customer_group"] = program.customer_group
#     if program.customer_territory:
#         filters["territory"] = program.customer_territory

#     if not filters:
#         frappe.throw("No Customer Group or Territory defined for this Loyalty Program")

#     customers = frappe.get_all("Customer", filters=filters, pluck="name")

#     for cust in customers:
#         frappe.db.set_value("Customer", cust, "loyalty_program", program.name)

#     program.custom_status = "Ongoing"
#     program.save(ignore_permissions=True)

#     frappe.db.commit()
#     return f"✅ Assigned Loyalty Program {program.name} to {len(customers)} customers"


@frappe.whitelist()
def assign_custom_loyalty_now(program_name):
    """Manually assign selected Loyalty Program to matching customers"""
    program = frappe.get_doc("Loyalty Program", program_name)

    current_date = getdate(today())
    if not (program.from_date and program.to_date):
        frappe.throw("This Loyalty Program does not have valid From/To dates")

    if not (program.from_date <= current_date <= program.to_date):
        frappe.throw(
            f"Loyalty Program {program.name} is not active today "
            f"(Valid from {program.from_date} to {program.to_date})"
        )

    filters = {}
    if program.customer_group:
        filters["customer_group"] = program.customer_group

    if program.customer_territory:
        if frappe.db.get_value("Territory", program.customer_territory, "is_group"):
            filters["territory"] = [
                "descendants of (inclusive)",
                program.customer_territory,
            ]
        else:
            filters["territory"] = program.customer_territory

    if not filters:
        frappe.throw("No Customer Group or Territory defined for this Loyalty Program")

    customers = frappe.get_all("Customer", filters=filters, pluck="name")

    assigned_count = 0
    skipped_count = 0

    for cust in customers:
        customer_doc = frappe.get_doc("Customer", cust)
        existing_lp = customer_doc.loyalty_program

        if existing_lp:
            existing_status = frappe.db.get_value(
                "Loyalty Program", existing_lp, "custom_status"
            )

            if existing_status == "Ongoing":
                skipped_count += 1
                continue
            elif existing_status in ("Expired", None):
                customer_doc.loyalty_program = program.name
                customer_doc.save(ignore_permissions=True)
                assigned_count += 1
        else:
            customer_doc.loyalty_program = program.name
            customer_doc.save(ignore_permissions=True)
            assigned_count += 1

    program.custom_status = "Ongoing"
    program.save(ignore_permissions=True)

    frappe.db.commit()

    return (
        f"✅ Assigned Loyalty Program {program.name} to {assigned_count} customers. "
        f"⏭ Skipped {skipped_count} customers (already have active LP)."
    )



def assign_loyalty_to_customers(lp):
    """Assign Loyalty Program to all customers matching criteria"""
    filters = {}
    if lp.customer_group:
        filters["customer_group"] = lp.customer_group
    if lp.customer_territory:
        filters["territory"] = lp.customer_territory

    if not filters:
        return

    customers = frappe.get_all("Customer", filters=filters, pluck="name")

    for cust in customers:
        frappe.db.set_value("Customer", cust, "loyalty_program", lp["name"])

    frappe.db.commit()
