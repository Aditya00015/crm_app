// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Target Distribution", {
    refresh: function (frm) {
        if (frm.is_new()) {
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Employee",
                    fields: ["*"]
                },
                callback: function (r) {
                    if (r.message) {
                        const response = r.message;
                        response.forEach(data => {
                            if (data.user_id === frappe.session.user) {
                                console.log("response", data);
                                frm.set_value("country", data.custom_country)
                                frm.set_value("state", data.custom_state_)
                                frm.set_value("district", data.custom_district)
                                frm.set_value("area", data.custom_area)
                                frm.refresh_field("country");
                                frm.refresh_field("state");
                                frm.refresh_field("district");
                                frm.refresh_field("area");
                            }
                        });
                    }
                }

            })
        }
    },
    sales_person: function (frm) {
        frappe.call({
            method: "frappe.client.get_list",
            args: {
                doctype: "Sales Person",
                filters: {
                    "name": frm.doc.sales_person
                },
                fields: ["employee"]
            },
            callback: function (r) {
                if (r.message && r.message.length > 0) {
                    const employeeName = r.message[0].employee;
                    frappe.call({
                        method: "frappe.client.get_list",
                        args: {
                            doctype: "Employee",
                            filters: {
                                "name": employeeName
                            },
                            fields: ["designation"]
                        },
                        callback: function (r) {
                            if (r.message && r.message.length > 0) {
                                const employeeData = r.message[0];
                                frm.set_value("designation", employeeData.designation);
                                frm.refresh_field("designation");
                            }
                        }
                    });
                }
            }
        });
    },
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
});
