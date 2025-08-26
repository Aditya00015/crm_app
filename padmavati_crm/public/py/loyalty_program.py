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

        overlapping = frappe.db.sql(
            """
            SELECT name 
            FROM `tabLoyalty Program`
            WHERE name != %s
              AND (
                    (from_date <= %s AND to_date >= %s) -- new start falls inside existing
                 OR (from_date <= %s AND to_date >= %s) -- new end falls inside existing
                 OR (from_date >= %s AND to_date <= %s) -- new record completely inside existing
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
    """On last day of the month, assign next month's Loyalty Program to all matching customers"""
    current_date = getdate(today())
    last_day = getdate(get_last_day(current_date))

    if current_date != last_day:
        return

    next_month_start = add_months(current_date, 1).replace(day=1)
    next_month_end = get_last_day(add_months(current_date, 1))

    upcoming_program = frappe.get_all(
        "Loyalty Program",
        filters={
            "from_date": ["between", [next_month_start, next_month_end]],
        },
        fields=["name", "customer_group", "customer_territory"],
        limit=1,
    )

    if not upcoming_program:
        return

    lp = upcoming_program[0]
    assign_loyalty_to_customers(lp)



@frappe.whitelist()
def assign_custom_loyalty_now(program_name):
    """Manually assign selected Loyalty Program to matching customers"""
    program = frappe.get_doc("Loyalty Program", program_name)

    # ✅ Check if program is active (today between from_date and to_date)
    current_date = getdate(today())
    if not (program.from_date and program.to_date):
        frappe.throw("This Loyalty Program does not have valid From/To dates")

    if not (program.from_date <= current_date <= program.to_date):
        frappe.throw(
            f"Loyalty Program {program.name} is not active today "
            f"(Valid from {program.from_date} to {program.to_date})"
        )

    # ✅ Apply only to customers matching filters
    filters = {}
    if program.customer_group:
        filters["customer_group"] = program.customer_group
    if program.customer_territory:
        filters["territory"] = program.customer_territory

    if not filters:
        frappe.throw("No Customer Group or Territory defined for this Loyalty Program")

    customers = frappe.get_all("Customer", filters=filters, pluck="name")

    for cust in customers:
        frappe.db.set_value("Customer", cust, "loyalty_program", program.name)

    frappe.db.commit()
    return f"✅ Assigned Loyalty Program {program.name} to {len(customers)} customers"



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
