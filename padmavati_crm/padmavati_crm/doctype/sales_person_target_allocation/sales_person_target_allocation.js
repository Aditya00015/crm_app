// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

var Total_Days_with_or_without_sundays;
var Total_days;
var Weeks_based_on_from_to;
frappe.ui.form.on('Sales Person Target Allocation', {
    consider_holiday_list(frm) {
        if (frm.doc.state.length > 0) {
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Holiday List",
                    filters: {
                        custom_geographic_state: frm.doc.state
                    },
                    fields: ["name"]
                },
                callback: (r) => {
                    let response = r.message[0].name;
                    frm.set_value("holiday_list", response);
                    frm.refresh_field("holiday_list")
                }
            })
        } else {
            frm.set_value("holiday_list", '');
            frm.refresh_field("holiday_list");
        }
    },
    refresh(frm) {
        if (frm.doc.status === "For Distribution" && frm.doc.type === "Urgent") {
			frm.add_custom_button(__("Distribute"), function () {
				frappe.model.open_mapped_doc({
                    method : "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.create_mapped_doc",
                    source_name : frm.doc.name,
                })
			});
		}
    }
});