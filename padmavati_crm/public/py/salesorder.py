import frappe
from frappe import _
from frappe.utils import now_datetime, nowdate, getdate, now, today


def check_and_update_credit_limit(doc, method):
    """Check Sales Person's Credit Limit before allowing submission of Sales Order."""

    if not doc.custom_sales_person:
        return

    employee = frappe.get_value(
        "Sales Person", {"name": doc.custom_sales_person}, "employee"
    )
    if not employee:
        return

    employee_data = frappe.get_doc("Employee", employee)
    credit_limit = employee_data.custom_credit_limit or 0

    total_cash_collected = doc.custom_advance_amount or 0
    outstanding_amount = doc.rounded_total - total_cash_collected

    if outstanding_amount > credit_limit:
        frappe.throw(
            _(
                f"Outstanding Amount ({outstanding_amount}) exceeds the Credit Limit ({credit_limit}) for {employee_data.employee_name}. Cannot submit Sales Order."
            ),
            title="Credit Limit Exceeded",
        )

    remaining_credit = max(credit_limit - outstanding_amount, 0)
    frappe.db.set_value(
        "Employee", employee_data.name, "custom_credit_limit", remaining_credit
    )

    if outstanding_amount > 0:
        create_credit_limit_entry(
            employee_data.name,
            entry_type="Deducted",
            credit_used=outstanding_amount,
            customer=doc.customer,
            sales_order=doc.name,
        )

    if outstanding_amount == 0:
        message = "Outstanding Amount is zero. Sales Order can be submitted."
    elif outstanding_amount == credit_limit:
        message = f"Outstanding Amount ({outstanding_amount}) has fully utilized the Credit Limit ({credit_limit}). Sales Order can be submitted."
    else:
        message = f"Outstanding Amount ({outstanding_amount}) is within the Credit Limit ({credit_limit}). Remaining Credit Limit: {remaining_credit}. Sales Order can be submitted."

    frappe.msgprint(_(message), title="Credit Check Passed")


def cancel_credit_limit_entry(doc, method):
    """Restore credit limit to employee when Sales Order is canceled."""

    if not doc.custom_sales_person:
        return

    employee = frappe.get_value(
        "Sales Person", {"name": doc.custom_sales_person}, "employee"
    )
    if not employee:
        return

    employee_data = frappe.get_doc("Employee", employee)

    returned_credit = doc.rounded_total - (doc.custom_advance_amount or 0)
    if returned_credit <= 0:
        return

    current_credit = employee_data.custom_credit_limit or 0
    updated_credit = current_credit + returned_credit

    frappe.db.set_value(
        "Employee", employee_data.name, "custom_credit_limit", updated_credit
    )

    create_credit_limit_entry(
        employee_data.name,
        entry_type="Adjusted",
        returned_credit=returned_credit,
        customer=doc.customer,
        sales_order=doc.name,
    )

    frappe.msgprint(
        _(
            f"Credit Limit Restored: {returned_credit} returned to {employee_data.employee_name}."
        ),
        title="Credit Restored",
    )


def restore_credit_after_cash_collection(doc, method):
    if doc.docstatus != 1:
        return

    if not doc.custom_sales_person:
        return

    prev_doc = doc.get_doc_before_save()
    previous_advance = prev_doc.custom_advance_amount or 0
    current_advance = doc.custom_advance_amount or 0

    if current_advance <= previous_advance:
        return

    new_cash_collected = current_advance - previous_advance

    employee = frappe.get_value("Sales Person", doc.custom_sales_person, "employee")
    if not employee:
        return
    
    employee_doc = frappe.get_doc("Employee", employee)
    current_credit_limit = employee_doc.custom_credit_limit or 0
    updated_credit_limit = current_credit_limit + new_cash_collected

    frappe.db.set_value("Employee", employee_doc.name, "custom_credit_limit", updated_credit_limit)

    create_credit_limit_entry(
        employee_doc.name,
        entry_type="Adjusted",
        returned_credit=new_cash_collected,
        customer=doc.customer,
        sales_order=doc.name,
    )

    frappe.msgprint(
        _(f"₹{new_cash_collected} collected. Credit restored for {employee_doc.employee_name}. New Credit Limit: ₹{updated_credit_limit}"),
        title="Credit Updated",
    )




def create_credit_limit_entry(
    employee_data,
    entry_type,
    returned_credit=None,
    credit_used=None,
    customer=None,
    sales_order=None,
):
    """Create an entry in Credit Limit Entry Doctype for credit tracking."""

    remaining_credit = frappe.db.get_value(
        "Employee", employee_data, "custom_credit_limit"
    )

    entry = frappe.get_doc(
        {
            "doctype": "Credit limit Entry",
            "employee": employee_data,
            "type": entry_type,
            "credit_used": credit_used,
            "returned_credit": returned_credit,
            "entry_date": nowdate(),
            "remaining_credit": remaining_credit,
            "customer": customer,
            "reference_doctype": "Sales Order",
            "reference_docname": sales_order,
        }
    )
    entry.insert(ignore_permissions=True)
    frappe.db.commit()


def validate_sales_order(doc, method):
    if doc.custom_sales_person and (not doc.sales_team or len(doc.sales_team) == 0):
        doc.append("sales_team", {
            "sales_person": doc.custom_sales_person,
            "allocated_percentage": 100,
            "incentives": doc.rounded_total,
        })
        doc.save()
        frappe.db.commit()

