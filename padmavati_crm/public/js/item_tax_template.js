frappe.ui.form.on('Item Tax Template', {
    onload: function(frm) {
        // Fetch the checkbox from Accounts Settings once when form loads
        frappe.db.get_single_value('Accounts Settings', 'gst_cess_pricing_rule_based')
        .then(value => {
            frm.gst_cess_enabled = !!value;

            // Hide/show the field in child table dynamically
            frm.fields_dict['taxes'].grid.toggle_reqd('custom_cess_on_mrp', false); // remove mandatory
            frm.fields_dict['taxes'].grid.toggle_display('custom_cess_on_mrp', frm.gst_cess_enabled);

            frm.fields_dict['taxes'].grid.refresh();
        });
    },
    refresh: function(frm) {
        // Ensure it updates also on refresh
        if (frm.gst_cess_enabled !== undefined) {
            frm.fields_dict['taxes'].grid.toggle_display('custom_cess_on_mrp', frm.gst_cess_enabled);
        }
    }
});

// Also when a new row is added to child table, hide/show immediately
frappe.ui.form.on('Item Tax Template Detail', {
    taxes_add: function(frm, cdt, cdn) {
        if (frm.gst_cess_enabled === false) {
            frappe.model.set_value(cdt, cdn, 'custom_cess_on_mrp', 0);
        }
    }
});
