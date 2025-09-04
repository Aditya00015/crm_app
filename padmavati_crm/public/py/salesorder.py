import frappe
from frappe import _
from frappe.utils import now_datetime, nowdate, getdate, now, today




from frappe.utils import flt
from erpnext.selling.doctype.sales_order.sales_order import SalesOrder

class CustomSalesOrder(SalesOrder):
    def calculate_taxes_and_totals(self):
        # Run ERPNext default calculation first
        super().calculate_taxes_and_totals()

        # Apply custom cess logic afterwards
        self.apply_custom_cess()

    def apply_custom_cess(self):
        for item in self.items:
            cess_value = 0

            if item.item_tax_template:
                taxes = frappe.get_all(
                    "Item Tax Template Detail",
                    filters={"parent": item.item_tax_template},
                    fields=["tax_type", "tax_rate", "custom_amount"],
                )
                for t in taxes:
                    if flt(t.custom_amount) > 0:
                        cess_value = flt(t.custom_amount)
                        break

            cess_amount = (item.qty or 0) * (cess_value or 0)

            # force update cess_amount after ERPNext resets it
            item.cess_amount = cess_amount

        # re-total taxes so cess_amount is included in grand total
        self.set_total_in_words()


            


# from frappe.utils import flt
# from erpnext.selling.doctype.sales_order.sales_order import SalesOrder

# class CustomSalesOrder(SalesOrder):
#     def calculate_taxes_and_totals(self):
#         # Call parent AccountsController.calculate_taxes_and_totals
#         super().calculate_taxes_and_totals()

#         # Now apply your custom cess logic
#         for item in self.items:
#             cess_value = 0

#             if item.item_tax_template:
#                 taxes = frappe.get_all(
#                     "Item Tax Template Detail",
#                     filters={"parent": item.item_tax_template},
#                     fields=["tax_type", "tax_rate", "custom_amount"],
#                 )

#                 for t in taxes:
#                     if flt(t.get("custom_amount")) > 0:
#                         cess_value = flt(t.get("custom_amount"))
#                         break

#             cess_amount = (flt(item.get("qty")) or 0) * (cess_value or 0)
#             item.cess_amount = cess_amount




def validate_sales_order(doc, method):
    if doc.custom_sales_person and (not doc.sales_team or len(doc.sales_team) == 0):
        doc.append("sales_team", {
            "sales_person": doc.custom_sales_person,
            "allocated_percentage": 100,
            "allocated_amount": doc.rounded_total,
        })



import frappe

def set_terms_and_contact(doc, method):
    # Set Contact Person
    contact = get_primary_contact(doc.customer)
    if contact:
        doc.contact_person = contact

    # Set Terms and Conditions
    tc = get_terms_and_conditions()
    if tc:
        doc.tc_name = tc

def get_primary_contact(customer):
    # Step 1: Try to get the primary contact
    primary_contact = frappe.db.sql("""
        SELECT parent FROM `tabDynamic Link`
        WHERE link_doctype = 'Customer' AND link_name = %s
        AND parenttype = 'Contact' AND parent IN (
            SELECT name FROM `tabContact` WHERE is_primary_contact = 1
        )
        LIMIT 1
    """, (customer,), as_dict=True)

    # Step 2: Fallback to most recent if no primary contact is found
    if not primary_contact:
        primary_contact = frappe.db.sql("""
            SELECT parent FROM `tabDynamic Link`
            WHERE link_doctype = 'Customer' AND link_name = %s
            AND parenttype = 'Contact'
            ORDER BY creation DESC
            LIMIT 1
        """, (customer,), as_dict=True)

    return primary_contact[0]["parent"] if primary_contact else None

def get_terms_and_conditions():
    result = frappe.db.sql("""
        SELECT name FROM `tabTerms and Conditions`
        WHERE selling = 1 AND custom_applicable_doctype = 'Sales Order'
        ORDER BY creation DESC LIMIT 1
    """, as_dict=True)

    return result[0]["name"] if result else None
