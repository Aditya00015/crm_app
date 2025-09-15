import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field

def execute():
    if not frappe.db.exists('Custom Field', {
        'dt': 'Accounts Settings',
        'fieldname': 'gst_cess_pricing_rule_based'
    }):
        custom_field = {
            'fieldname': 'gst_cess_pricing_rule_based',
            'label': 'GST & Cess Pricing Rule',  # must be <=140 chars
            'fieldtype': 'Check',
            'insert_after': 'add_taxes_from_item_tax_template',
            'default': '0',
            'description': (
                'GST applies to the selling price (per pricing rule), '
                'and cess applies based on the MRP (per item price), '
                'without considering the Selling Price.'
            )
        }

        create_custom_field('Accounts Settings', custom_field)
        frappe.clear_cache(doctype='Accounts Settings')
