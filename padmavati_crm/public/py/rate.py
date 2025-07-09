import frappe
from frappe.utils import flt

def override_item_prices(doc, method):
    if doc.coupon_code:
        for item in doc.items:
            # If it's a free item, make rate zero
            if item.get("is_free_item"):  # Custom checkbox field
                item.rate = 0
                item.discount_percentage = 0
                item.price_list_rate = 0
            else:
                # Get rate from Item Price
                item_price = frappe.db.get_value(
                    "Item Price",
                    {
                        "item_code": item.item_code,
                        "price_list": doc.selling_price_list
                    },
                    "price_list_rate"
                )

                if item_price:
                    item.rate = flt(item_price)
                    item.discount_percentage = 0
                    item.price_list_rate = flt(item_price)

        doc.calculate_taxes_and_totals()
