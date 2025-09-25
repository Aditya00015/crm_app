import frappe, json
from india_compliance.gst_india.overrides.transaction import ItemGSTDetails as BaseItemGSTDetails
from frappe.utils import flt, rounded

class CustomItemGSTDetails(BaseItemGSTDetails):
    """Your overridden GST Details class with custom cess logic"""
    def update(self, doc):
        """Ensure cess logic runs on update."""
        self.doc = doc
        if not self.doc.get("items"):
            return

        self.get_item_defaults()
        self.set_tax_amount_precisions(doc.doctype)

        # Always run our extended set_item_code_wise_tax_details
        self.set_item_code_wise_tax_details()
        self.update_tax_details_by_item_code()
        # self.set_item_name_wise_tax_details()

    def set_item_code_wise_tax_details(self):
        # 1️⃣ Run the standard ERPNext logic first
        super().set_item_code_wise_tax_details()
        

        total_cess_amount = 0
        item_wise_cess_map = {}

        for item in self.doc.get("items"):
            item_key = item.item_code or item.item_name
            item_taxes = self.item_tax_details.get(item_key)
            if not item_taxes:
                continue
            

            # 2️⃣ If our custom cess flag enabled → override cess amount
            if self._is_custom_cess_enabled(item):
                cess_rate = item_taxes.get("cess_rate", 0)
                if cess_rate:
                    # MRP-based cess
                    mrp_value = frappe.db.get_value(
                        "Item Price",
                        {"item_code": item.item_code, "price_list": "Standard Selling"},
                        "price_list_rate",
                    ) or 0
                    print(mrp_value)

                    new_cess_amount = (mrp_value * cess_rate / 100) * item.qty
                    item_taxes["cess_amount"] = new_cess_amount
                    total_cess_amount += new_cess_amount
                    item_wise_cess_map[item_key] = [cess_rate, new_cess_amount]

            else:
                # 3️⃣ Keep ERPNext’s default cess calculation
                cess_amount = item_taxes.get("cess_amount", 0)
                if cess_amount:
                    total_cess_amount += cess_amount
                    item_wise_cess_map[item_key] = [item_taxes.get("cess_rate", 0), cess_amount]

        # 4️⃣ Push cess amount to tax rows
        previous_total = self.doc.total or 0
        for tax_row in self.doc.taxes:
            if tax_row.gst_tax_type == "cess":
                tax_row.tax_amount = total_cess_amount
                tax_row.base_tax_amount = total_cess_amount
                tax_row.base_tax_amount_after_discount_amount = total_cess_amount
                tax_row.tax_amount_after_discount_amount=total_cess_amount
                tax_row.item_wise_tax_detail = json.dumps(item_wise_cess_map)

            if tax_row.included_in_print_rate:
                tax_row.base_total = flt(previous_total - tax_row.tax_amount)
            else:
                tax_row.base_total = flt(previous_total + tax_row.tax_amount)

            tax_row.total = tax_row.base_total
            previous_total = tax_row.base_total

        # 5️⃣ Update totals
        # 5️⃣ Update grand totals after custom cess logic
        if self.doc.get("taxes"):
            included_tax_sum = sum(tax.tax_amount for tax in self.doc.taxes if tax.included_in_print_rate)
            normal_tax_sum = sum(tax.tax_amount for tax in self.doc.taxes if not tax.included_in_print_rate)

            self.doc.total_taxes_and_charges = flt(
                normal_tax_sum,
                self.doc.precision("total_taxes_and_charges"),
            )

            # Grand total in transaction currency
            self.doc.grand_total = self.doc.total + normal_tax_sum

            # Base grand total (company currency)
            conversion_rate = flt(self.doc.get("conversion_rate") or 1)
            self.doc.base_grand_total = flt(
                self.doc.grand_total * conversion_rate,
                self.doc.precision("base_grand_total"),
            )

            # Rounded total in company currency
            self.doc.rounded_total = rounded(self.doc.base_grand_total)
        else:
            self.doc.total_taxes_and_charges = 0.0
            self.doc.base_grand_total = self.doc.total


    def _is_custom_cess_enabled(self, item):
        if not item.get("item_tax_template"):
            return False
        template_name = item.get("item_tax_template")
        child_rows = frappe.get_all(
            "Item Tax Template Detail",
            filters={"parent": template_name, "custom_cess_on_mrp": 1},
            fields=["name"],
            limit=1
        )
        return bool(child_rows)
