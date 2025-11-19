import frappe
from frappe import _
from frappe.utils import now_datetime, nowdate, getdate, now, today




from frappe.utils import flt
from erpnext.selling.doctype.sales_order.sales_order import SalesOrder


import frappe, json
from frappe.utils import flt,rounded

def apply_custom_cess(doc, method=None):
    print("\n\n[DEBUG] apply_custom_cess called")

    total_cess_amount = 0
    item_wise_cess_map = {}

    if not doc.get("items") or not doc.get("taxes"):
        return

    # --- Calculate cess for each item ---
    for item in doc.get("items"):
        for tax_row in doc.get("taxes"):
            if tax_row.gst_tax_type == "cess":
                # if tax_row.custom_apply_tax_on_mrp ==1:
                    cess_rate = flt(tax_row.rate)

                    if cess_rate:
                        # Get MRP (price list rate)
                        mrp_value = frappe.db.get_value(
                            "Item Price",
                            {"item_code": item.item_code, "price_list": "Standard Selling"},
                            "price_list_rate"
                        ) or 0

                        cess_amount = (mrp_value * cess_rate / 100) * flt(item.qty)

                        print(f"[DEBUG] Item: {item.item_code}, "
                            f"MRP={mrp_value}, Rate={cess_rate}, Qty={item.qty}, "
                            f"Cess Amount={cess_amount}")

                        total_cess_amount += cess_amount
                        item_wise_cess_map[item.item_code] = [cess_rate, cess_amount]

    # --- Update cess tax rows ---
    for tax_row in doc.get("taxes"):
        if tax_row.gst_tax_type == "cess":
            # if tax_row.custom_apply_tax_on_mrp ==1:
                tax_row.tax_amount = total_cess_amount
                tax_row.base_tax_amount = total_cess_amount
                tax_row.base_tax_amount_after_discount_amount = total_cess_amount
                tax_row.tax_amount_after_discount_amount = total_cess_amount
                tax_row.item_wise_tax_detail = json.dumps(item_wise_cess_map)

                # ✅ If "included in print rate" is checked,
                # back-calc from inclusive price instead of adding on top
                if tax_row.included_in_print_rate:
                    doc.included_in_print_rate = 1
                    # Reduce net total to avoid double-adding cess
                    doc.net_total = flt(doc.total - total_cess_amount)
                    doc.base_net_total = doc.net_total

    # --- Refresh totals ---
    doc.total_taxes_and_charges = sum(flt(t.tax_amount) for t in doc.get("taxes"))
    doc.grand_total = doc.base_net_total + doc.total_taxes_and_charges

    # ✅ If cess is marked as inclusive, ensure grand total = item total (not added twice)
    if any(t.gst_tax_type == "cess" and t.included_in_print_rate for t in doc.get("taxes")):
        doc.grand_total = doc.total  # keep grand total same as item total when inclusive

    doc.rounded_total = rounded(doc.grand_total)

    print(f"[DEBUG] Totals recalculated: Net={doc.net_total}, "
          f"Taxes={doc.total_taxes_and_charges}, Grand={doc.grand_total}")
# class CustomSalesOrder(SalesOrder):
#     def calculate_taxes_and_totals(self):
#         # Run ERPNext default calculation first
#         super().calculate_taxes_and_totals()

#         # Apply custom cess logic afterwards
#         self.apply_custom_cess()

#     def apply_custom_cess(self):
#         for item in self.items:
#             cess_value = 0

#             if item.item_tax_template:
#                 taxes = frappe.get_all(
#                     "Item Tax Template Detail",
#                     filters={"parent": item.item_tax_template},
#                     fields=["tax_type", "tax_rate", "custom_amount"],
#                 )
#                 for t in taxes:
#                     if flt(t.custom_amount) > 0:
#                         cess_value = flt(t.custom_amount)
#                         break

#             cess_amount = (item.qty or 0) * (cess_value or 0)

#             # force update cess_amount after ERPNext resets it
#             item.cess_amount = cess_amount

#         # re-total taxes so cess_amount is included in grand total
#         self.set_total_in_words()

        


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


def update_sales_team(doc, method):
    if doc.custom_sales_person and (not doc.sales_team or len(doc.sales_team) == 0):
        doc.append("sales_team", {
            "sales_person": doc.custom_sales_person,
            "allocated_percentage": 100,
            "allocated_amount": doc.rounded_total,
        })
        frappe.db.commit()  # Ensure the change is saved