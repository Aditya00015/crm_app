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
    onload(frm) {
        frm.set_query("designation", function () {
            return {
                query: "padmavati_crm.controllers.queries.customGroup_query",
                filters: {
                    "custom_is_salesperson" : 1
                }
            }
        })
    },
    territory_type(frm) {
        if (frm.doc.territory_type) {
            frm.set_query("territory", function () {
                return {
                    filters: {
                        "custom_territory_type": frm.doc.territory_type
                    }
                }
            })
        }
    }
});


frappe.ui.form.on("Item Breakdown", {
    target_per_month(frm, cdt, cdn) {
        let child = locals[cdt][cdn];
        child.salary_per_month = Math.round(child.margin * child.target_per_month)
        frm.refresh_field("itemgroups")
    }
})