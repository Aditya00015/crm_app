// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Weeks Master", {
    fiscal_year(frm) {
        frm.call("get_fiscal_year_weeks").then((r) => {
            frm.clear_table("weeks");
            r.message.forEach(week => {
                frm.add_child("weeks", {
                    week_start: week.weekStart,
                    week_end: week.weekEnd,
                });
            })
            frm.refresh_field("weeks");
        })
    },
});
