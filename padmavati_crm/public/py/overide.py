import frappe
from india_compliance.gst_india.overrides.transaction import ItemGSTDetails as BaseItemGSTDetails
from india_compliance.gst_india.overrides.transaction import *
from frappe.utils import flt, cint, rounded

class CustomItemGSTDetails(BaseItemGSTDetails):
    """Your overridden GST Details class with custom cess logic"""

    def set_item_wise_tax_details(self):
        """
        Extended version of parent set_item_wise_tax_details with custom cess logic.
        """
        # 1️⃣ First run the original logic to populate self.item_tax_details
        super().set_item_wise_tax_details()
        print("\n\n\n\n\nCustomItemGSTDetails: set_item_wise_tax_details called")
        # 2️⃣ Now add your custom cess logic and document-level recalculations
        total_cess_amount = 0
        item_wise_cess_map = {}

        for item in self.doc.get("items"):
            item_key = item.item_code or item.item_name
            item_taxes = self.item_tax_details.get(item_key)
            if not item_taxes:
                continue

            cess_rate = item_taxes.get("cess_rate", 0)
            if cess_rate:
                mrp_value = frappe.db.get_value(
                    "Item Price",
                    {"item_code": item.item_code, "price_list": "Standard Selling"},
                    "price_list_rate",
                ) or 0

                new_cess_amount = (mrp_value * cess_rate / 100) * item.qty
                item_taxes["cess_amount"] = new_cess_amount
                total_cess_amount += new_cess_amount
                item_wise_cess_map[item_key] = [cess_rate, new_cess_amount]

        # 3️⃣ Update the tax row(s)
        previous_total = self.doc.total or 0
        for tax_row in self.doc.taxes:
            if tax_row.gst_tax_type == "cess":
                tax_row.tax_amount = total_cess_amount
                tax_row.base_tax_amount = total_cess_amount
                tax_row.base_tax_amount_after_discount_amount = total_cess_amount
                tax_row.item_wise_tax_detail = json.dumps(item_wise_cess_map)

            # 🔑 Adjust base_total depending on included_in_print_rate
            if tax_row.included_in_print_rate:
                tax_row.base_total = flt(previous_total - tax_row.tax_amount)
            else:
                tax_row.base_total = flt(previous_total + tax_row.tax_amount)

            tax_row.total = tax_row.base_total
            previous_total = tax_row.base_total

        # 4️⃣ Update document-level totals
        if self.doc.get("taxes"):
            included_tax_sum = sum(
                tax.tax_amount for tax in self.doc.taxes if tax.included_in_print_rate
            )
            normal_tax_sum = sum(
                tax.tax_amount for tax in self.doc.taxes if not tax.included_in_print_rate
            )

            self.doc.total_taxes_and_charges = flt(
                normal_tax_sum,
                self.doc.precision("total_taxes_and_charges"),
            )

            self.doc.grand_total = self.doc.total + normal_tax_sum
            self.doc.rounded_total = rounded(self.doc.grand_total)
        else:
            self.doc.total_taxes_and_charges = 0.0

        frappe.logger().debug("Custom cess logic applied in CustomItemGSTDetails")