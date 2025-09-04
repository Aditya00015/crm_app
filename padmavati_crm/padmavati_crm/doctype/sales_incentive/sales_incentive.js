// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Sales Incentive", {
    refresh(frm) {
        // Add button only if doc is saved (not new)
        if (!frm.is_new()) {
            frm.add_custom_button(__('Update Daily Achieved'), function () {
                frappe.call({
                    method: "padmavati_crm.padmavati_crm.doctype.sales_incentive.sales_incentive.update_daily_achieved",
                    args: {
                        docname: frm.doc.name  // pass current Sales Incentive name
                    },
                    callback: function (r) {
                        if (!r.exc) {
                            frappe.msgprint(__('Daily Achieved Updated Successfully'));
                            frm.reload_doc(); // refresh form
                        }
                    }
                });
            }, __("Actions")); // Group under "Actions" dropdown
        }
    }
});

