__version__ = "1.2.0"



import importlib

def monkey_patch_item_gst_overrides():
    """Monkey-patch India Compliance GST classes."""
    from padmavati_crm.public.py.overide import (
        CustomItemGSTDetails,
        CustomItemGSTTreatment,
    )

    m = importlib.import_module("india_compliance.gst_india.overrides.transaction")

    # Replace both classes at runtime
    m.ItemGSTDetails = CustomItemGSTDetails
    m.ItemGSTTreatment = CustomItemGSTTreatment

# Run patch immediately
monkey_patch_item_gst_overrides()
