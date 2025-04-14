import frappe
from frappe import _
from frappe.utils import now_datetime, nowdate, getdate, now, today

from erpnext.stock.doctype.delivery_note.delivery_note import DeliveryNote


class CustomDeliveryNote(DeliveryNote):
    def on_submit(self):
        super().on_submit()
        self.update_credit_limit()

    def update_credit_limit(self):
        if self.is_return:
            delivery_note = frappe.get_doc("Delivery Note", self.return_against)
            if delivery_note.custom_advance_amount == delivery_note.rounded_total:
                return

            else:
                employee = frappe.get_value(
                    "Sales Person", {"name": self.custom_sales_person}, "employee"
                )

                if not employee:
                    return

                remaining_credit = (
                    delivery_note.rounded_total - delivery_note.custom_advance_amount
                )
                rounded_total = abs(self.rounded_total)

                employee_data = frappe.get_doc("Employee", employee)

                if rounded_total >= remaining_credit:
                    updated_credit = (
                        employee_data.custom_credit_limit + remaining_credit
                    )
                    create_credit_limit_entry(
                        employee_data.name,
                        self.name,
                        self.customer,
                        entry_type="Adjusted",
                        returned_credit=remaining_credit,
                    )

                    frappe.db.set_value(
                        "Employee",
                        employee_data.name,
                        "custom_credit_limit",
                        updated_credit,
                    )
                else:
                    updated_credit = employee_data.custom_credit_limit + rounded_total
                    create_credit_limit_entry(
                        employee_data.name,
                        self.name,
                        self.customer,
                        entry_type="Adjusted",
                        returned_credit=rounded_total,
                    )

                    frappe.db.set_value(
                        "Employee",
                        employee_data.name,
                        "custom_credit_limit",
                        updated_credit,
                    )


def create_credit_limit_entry(
    employee_data, delivery_name, customername, entry_type, returned_credit=0
):
    """Create an entry in Credit Limit Entry Doctype for credit tracking."""

    remaining_credit = frappe.db.get_value(
        "Employee", employee_data, "custom_credit_limit"
    )

    entry = frappe.get_doc(
        {
            "doctype": "Credit limit Entry",
            "reference_doctype": "Delivery Note",
            "reference_docname": delivery_name,
            "customer": customername,
            "employee": employee_data,
            "type": entry_type,
            "remaining_credit": remaining_credit,
            "returned_credit": returned_credit,
            "entry_date": nowdate(),
        }
    )
    entry.insert(ignore_permissions=True)
    frappe.db.commit()
