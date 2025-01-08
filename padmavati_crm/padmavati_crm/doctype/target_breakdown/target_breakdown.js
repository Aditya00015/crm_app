// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Target Breakdown", {
    ctc(frm) {
        if (frm.doc.ctc > 0) {
            let perMonthSalary = frm.doc.ctc / 12
            frm.set_value("per_month_salary", perMonthSalary)
            frm.refresh_field("per_month_salary")
        }
        else {
            return
        }
    },
});


frappe.ui.form.on("Item Breakdown", {
    target_per_month(frm, cdt, cdn) {
        let child = locals[cdt][cdn];
        child.salary_per_month = Math.round(child.margin * child.target_per_month)
        frm.refresh_field("itemgroups")
    }
})