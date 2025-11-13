// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Material Refill", {
    refresh(frm) {
        frm.set_query("material", function () {
            return {
                filters: {
                    item_group: "Raw Material"
                }
            };
        });
    },
});
