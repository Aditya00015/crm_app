// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Incentive Setup", {
	refresh(frm) {
        frm.set_df_property("calculation_type", "read_only", 1);

        // ✅ Add custom button
          frm.add_custom_button("Generate Incentives", () => {
            frappe.call({
                method: "padmavati_crm.padmavati_crm.doctype.incentive_setup.incentive_setup.generate_incentives",
                args: {
                    incentive_setup: frm.doc.name
                },
                freeze: true,
                freeze_message: __("Generating Sales Incentives..."),
                callback: function(r) {
                    if (!r.exc) {
                        frappe.msgprint(__("Sales Incentives generation started in background."));
                    }
                }
            });
        }, "Actions");
    },
       designation(frm) {
        if (frm.doc.designation) {
            frappe.db.get_value("Designation", frm.doc.designation, "custom_is_parent_sales_person")
                .then(r => {
                    if (r && r.message) {
                        if (r.message.custom_is_parent_sales_person) {
                            frm.set_df_property("calculation_type", "read_only", 0);
                            frm.set_value("calculation_type", "");
                        } else {
                            frm.set_df_property("calculation_type", "read_only", 1);
                            frm.set_value("calculation_type", "Assigned Incentive");
                        }
                    }
                });
        } else {
            frm.set_df_property("calculation_type", "read_only", 1);
            frm.set_value("calculation_type", "Assigned Incentive");
        }
    }
});
