import frappe, json
from india_compliance.gst_india.overrides.transaction import ItemGSTDetails as BaseItemGSTDetails
from frappe.utils import flt, rounded
from erpnext.accounts.doctype.sales_invoice.sales_invoice import SalesInvoice
class CustomItemGSTDetails(BaseItemGSTDetails):
    """Your overridden GST Details class with custom cess logic"""
    def update(self, doc):
        print("call this")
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
                    if self.doc.doctype in ["Purchase Invoice", "Purchase Order", "Purchase Receipt"]:
                        price_list = "Standard Buying"
                    else:
                        price_list = "Standard Selling"

                    # MRP-based cess
                    mrp_value = frappe.db.get_value(
                        "Item Price",
                        {"item_code": item.item_code,"price_list":price_list},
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
                print(tax_row.item_wise_tax_detail)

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
        # Sum normal taxes (not included in print rate)
        normal_tax_sum = sum(
            flt(t.tax_amount) for t in self.doc.taxes if not t.included_in_print_rate
        )

        # Sum included taxes
        included_tax_sum = sum(
            flt(t.tax_amount) for t in self.doc.taxes if t.included_in_print_rate
        )

        # 1️⃣ Transaction currency totals
        self.doc.total_taxes_and_charges = flt(
            normal_tax_sum,
            self.doc.precision("total_taxes_and_charges")
        )

        # 2️⃣ Base currency totals
        conversion_rate = flt(self.doc.get("conversion_rate") or 1)
        self.doc.base_total_taxes_and_charges = flt(
            normal_tax_sum * conversion_rate,
            self.doc.precision("base_total_taxes_and_charges")
        )

        # 3️⃣ Grand totals
        self.doc.grand_total = flt(self.doc.total + normal_tax_sum)
        self.doc.base_grand_total = flt(
            self.doc.grand_total * conversion_rate,
            self.doc.precision("base_grand_total"),
        )

        # 4️⃣ Outstanding only for Sales Invoice
        if self.doc.doctype == "Sales Invoice":
            self.doc.outstanding_amount = flt(
                self.doc.base_grand_total - flt(self.doc.total_advance),
                self.doc.precision("outstanding_amount"),
            )

        # 5️⃣ Rounded total
        self.doc.rounded_total = rounded(self.doc.base_grand_total)

        # Force-write: ERPNext sometimes overwrites again during save()
        frappe.db.set_value(
            self.doc.doctype,
            self.doc.name,
            "base_total_taxes_and_charges",
            self.doc.base_total_taxes_and_charges,
        )
        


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



class CustomSalesInvoice(SalesInvoice):
    def __init__(self, *args, **kwargs):
        print("Custom SalesInvoice LOADED ✔")
        super().__init__(*args, **kwargs)


    def make_customer_gl_entry(self, gl_entries):
        """Fully override ERPNext customer GL creation"""

        # ---- Original ERPNext logic (copied) ----
        grand_total = (
            self.rounded_total
            if (self.rounding_adjustment and self.rounded_total)
            else self.grand_total
        )

        base_grand_total = frappe.utils.flt(
            self.base_rounded_total
            if (self.base_rounding_adjustment and self.base_rounded_total)
            else self.base_grand_total,
            self.precision("base_grand_total"),
        )

        if grand_total and not self.is_internal_transfer():
            against_voucher = (
                self.return_against
                if self.is_return and self.return_against and not self.update_outstanding_for_self
                else self.name
            )


            gl_entries.append(
                self.get_gl_dict(
                    {
                        "account": self.debit_to,
                        "party_type": "Customer",
                        "party": self.customer,
                        "due_date": self.due_date,
                        "against": self.against_income_account,
                        "debit": grand_total,
                        "debit_in_account_currency": (
                            grand_total
                        ),
                        "debit_in_transaction_currency": grand_total,
                        "against_voucher": against_voucher,
                        "against_voucher_type": self.doctype,
                        "cost_center": self.cost_center,
                        "project": self.project,
                    },
                    self.party_account_currency,
                    item=self,
                )
            )

  