// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Months Master", {
	month(frm) {
        frm.call("get_dates").then((r) => {
            frm.refresh_field("month_start")
            frm.refresh_field("month_end")
            frm.refresh_field("total_days")
        })
	},
});
