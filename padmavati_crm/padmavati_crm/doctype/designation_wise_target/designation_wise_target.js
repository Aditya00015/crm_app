// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Designation Wise Target", {
	refresh(frm) {
        frm.set_query("designation", () => {
            return {
                filters: {
                    "custom_is_salesperson" : 1
                }
            } 
        })
	},
});
