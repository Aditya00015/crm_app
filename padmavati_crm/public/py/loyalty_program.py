import frappe
from frappe import _
from frappe.utils import today, get_last_day, add_months, getdate, add_days
from erpnext.accounts.doctype.loyalty_program.loyalty_program import LoyaltyProgram


class customLoyaltyProgram(LoyaltyProgram):
    def validate(self):
        self.check_overlapping_programs()

    def check_overlapping_programs(self):
        """Ensure no overlapping Loyalty Program date ranges exist based on filled fields"""

        if not (self.from_date and self.to_date):
            return

        # Date overlap condition
        date_condition = """
            (from_date <= %s AND to_date >= %s)
         OR (from_date <= %s AND to_date >= %s)
         OR (from_date >= %s AND to_date <= %s)
        """
        date_values = [
            self.from_date,
            self.from_date,
            self.to_date,
            self.to_date,
            self.from_date,
            self.to_date,
        ]

        # Build dynamic conditions based on fields filled
        if self.customer_group and self.customer_territory:
            # Case 1: Both filled → check exact match
            sql = f"""
                SELECT name 
                FROM `tabLoyalty Program`
                WHERE name != %s
                  AND customer_group = %s
                  AND customer_territory = %s
                  AND ({date_condition})
            """
            values = [
                self.name,
                self.customer_group,
                self.customer_territory,
            ] + date_values
            conflict_msg = f"and customer group '{self.customer_group}' + territory '{self.customer_territory}'"

        elif self.customer_group:
            # Case 2: Only customer_group filled
            sql = f"""
                SELECT name 
                FROM `tabLoyalty Program`
                WHERE name != %s
                  AND customer_group = %s
                  AND ({date_condition})
            """
            values = [self.name, self.customer_group] + date_values
            conflict_msg = f"and customer group '{self.customer_group}'"

        elif self.customer_territory:
            # Case 3: Only customer_territory filled
            sql = f"""
                SELECT name 
                FROM `tabLoyalty Program`
                WHERE name != %s
                  AND customer_territory = %s
                  AND ({date_condition})
            """
            values = [self.name, self.customer_territory] + date_values
            conflict_msg = f"and territory '{self.customer_territory}'"

        else:
            # Case 4: Neither filled → global date overlap
            sql = f"""
                SELECT name 
                FROM `tabLoyalty Program`
                WHERE name != %s
                  AND ({date_condition})
            """
            values = [self.name] + date_values
            conflict_msg = ""

        overlapping = frappe.db.sql(sql, tuple(values), as_dict=True)

        if overlapping:
            frappe.throw(
                _(
                    f"Loyalty Program {overlapping[0].name} already exists for this date range {conflict_msg}."
                )
            )


@frappe.whitelist(allow_guest=True)
def loyalty_program_month_end_rollover():
    """Expire programs after their end date and assign new programs that start today"""
    current_date = getdate(today())

    # ---- 1. Expire programs that ended yesterday ----
    yesterday = add_days(current_date, -1)
    expiring_programs = frappe.get_all(
        "Loyalty Program",
        filters={"to_date": yesterday},
        fields=["name", "custom_status"],
    )

    for prog in expiring_programs:
        doc = frappe.get_doc("Loyalty Program", prog.name)
        doc.custom_status = "Expired"
        doc.auto_opt_in = 0
        doc.save(ignore_permissions=True)

    # ---- 2. Check if a new program starts today ----
    starting_today = frappe.get_all(
        "Loyalty Program",
        filters={"from_date": current_date, "auto_opt_in": 1},
        fields=["name", "customer_group", "customer_territory", "custom_status"],
        limit=1,
    )

    if not starting_today:
        return "ℹ️ No new Loyalty Program starting today."

    lp = starting_today[0]

    # ---- 3. Mark new program as ongoing ----
    doc = frappe.get_doc("Loyalty Program", lp.name)
    doc.custom_status = "Ongoing"
    doc.save(ignore_permissions=True)

    frappe.db.commit()

    # ---- 4. Assign program to customers ----
    assigned_count = assign_loyalty_to_customers(doc)

    frappe.db.commit()
    return f"✅ Loyalty Program {lp.name} started today and assigned to {assigned_count} customers."



def assign_loyalty_to_customers(lp):
    """Assign Loyalty Program to all customers matching criteria"""
    filters = {}
    if lp.customer_group:
        filters["customer_group"] = lp.customer_group
    if lp.customer_territory:
        if frappe.db.get_value("Territory", lp.customer_territory, "is_group"):
            filters["territory"] = [
                "descendants of (inclusive)",
                lp.customer_territory,
            ]
        else:
            filters["territory"] = lp.customer_territory
    customers = frappe.get_all("Customer", filters=filters, pluck="name")


    for cust in customers:
        customer_doc = frappe.get_doc("Customer", cust)
        customer_doc.loyalty_program = lp.name
        customer_doc.save(ignore_permissions=True)

    # return number of customers updated
    return len(customers)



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

    for cust in customers:
        customer_doc = frappe.get_doc("Customer", cust)
        customer_doc.loyalty_program = program.name
        customer_doc.save(ignore_permissions=True)
        assigned_count += 1

    program.custom_status = "Ongoing"
    program.save(ignore_permissions=True)

    frappe.db.commit()

    return f"✅ Assigned Loyalty Program {program.name} to {assigned_count} customers. "





def assign_loyalty_to_new_customer(doc, method):
    """Assign loyalty program to newly created customers if matching"""
    current_date = getdate(today())

    active_programs = frappe.get_all(
        "Loyalty Program",
        filters={
            "from_date": ["<=", current_date],
            "to_date": [">=", current_date],
            "custom_status": "Ongoing",
            "auto_opt_in": 1,
        },
        fields=["name", "customer_group", "customer_territory"],
    )

    if not active_programs:
        return

    for lp in active_programs:
        if lp.customer_group and lp.customer_group != doc.customer_group:
            continue
        if lp.customer_territory and lp.customer_territory != doc.territory:
            continue
        
        doc.loyalty_program = lp.name
        break 
