__version__ = "1.2.0"

import importlib

def monkey_patch_item_gst_overrides():
    """Monkey-patch India Compliance GST classes."""
    from padmavati_crm.public.py.overide import (
        CustomItemGSTDetails,
        # CustomItemGSTTreatment,
    )

    m = importlib.import_module("india_compliance.gst_india.overrides.transaction")

    # Replace both classes at runtime
    m.ItemGSTDetails = CustomItemGSTDetails
    # m.ItemGSTTreatment = CustomItemGSTTreatment


def monkey_patch_sales_invoice():
    """
    Monkey patch ERPNext SalesInvoice so we can override make_customer_gl_entry()
    """
    from  padmavati_crm.public.py.overide import  CustomSalesInvoice

    # import the module where ERPNext keeps SalesInvoice
    s = importlib.import_module("erpnext.accounts.doctype.sales_invoice.sales_invoice")

    # 🔥 Replace SalesInvoice class globally
    s.SalesInvoice = CustomSalesInvoice

    print("✔ SalesInvoice class monkey-patched successfully")


# Run patches immediately at import time
monkey_patch_item_gst_overrides()
monkey_patch_sales_invoice()
