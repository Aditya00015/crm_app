// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Target Settings", {
    refresh(frm) {
        console.log(frm)
        frm.set_query("designations", () => {
            return {
                filters: {
                    custom_is_salesperson: ["=", 1],
                },
            };
        });
    },
});
