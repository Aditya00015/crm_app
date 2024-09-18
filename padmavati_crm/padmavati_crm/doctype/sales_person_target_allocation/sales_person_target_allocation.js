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
    // to_date(frm) {
    //     frappe.call({
    //         method: "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.get_total_days",
    //         args: {
    //             from_date: frm.doc.from_date,
    //             to_date: frm.doc.to_date,
    //             include_sundays: frm.doc.include_sundays
    //         },
    //         callback: (response) => {
    //             let Total_Days_with_or_without_sundays_response = response.message;
    //             let Total_Days_with_or_without_sundays = Total_Days_with_or_without_sundays_response.dates;

    //             if (frm.doc.consider_holiday_list) {
    //                 frappe.call({
    //                     method: "frappe.client.get",
    //                     args: {
    //                         doctype: "Holiday List",
    //                         name: frm.doc.holiday_list
    //                     },
    //                     callback: (r) => {
    //                         let holidays = r.message.holidays;
    //                         frappe.call({
    //                             method: "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.filter_holidays",
    //                             args: {
    //                                 list_of_holidays: holidays,
    //                                 from_date: frm.doc.from_date,
    //                                 end_date: frm.doc.to_date
    //                             },
    //                             callback: (r) => {
    //                                 let Total_Holiday_dates = r.message;
    //                                 let Total_days = Total_Days_with_or_without_sundays.filter(date => !Total_Holiday_dates.includes(date));

    //                                 processWeeksAndTargets(frm, Total_days, Total_Holiday_dates);
    //                             }
    //                         });
    //                     }
    //                 });
    //             } else {
    //                 let Total_days = Total_Days_with_or_without_sundays;
    //                 processWeeksAndTargets(frm, Total_days, Total_Holiday_dates);
    //             }
    //         }
    //     });
    // },
    // designation(frm) {
    //     if (frm.doc.designation && frm.doc.designation.length > 0) {
    //         frm.add_custom_button(__("Fetch Sales Person"), () => {
    //             // Function to dynamically build the filters based on available values
    //             let filters = {};

    //             if (frm.doc.area) {
    //                 filters["custom_area"] = frm.doc.area;
    //             }
    //             if (frm.doc.country) {
    //                 filters["custom_country"] = frm.doc.country;
    //             }
    //             if (frm.doc.state) {
    //                 filters["custom_state_"] = frm.doc.state;
    //             }
    //             if (frm.doc.district) {
    //                 filters["custom_district"] = frm.doc.district;
    //             }
    //             if (frm.doc.designation) {
    //                 filters["designation"] = frm.doc.designation;
    //             }

    //             // Make the call with dynamic filters
    //             frappe.call({
    //                 method: "frappe.client.get_list",
    //                 args: {
    //                     doctype: "Employee",
    //                     filters: filters,
    //                     fields: ["*"]
    //                 },
    //                 callback: function (r) {
    //                     if (r.message) {
    //                         const response = r.message;
    //                         response.forEach(data => {
    //                             if (data.user_id !== frappe.session.user) {

    //                                 frappe.call({
    //                                     method: "frappe.client.get_list",
    //                                     args: {
    //                                         doctype: "Sales Person",
    //                                         filters: {
    //                                             "employee": data.name
    //                                         },
    //                                         fields: ["name"]
    //                                     },
    //                                     callback: function (salesPersonResponse) {
    //                                         if (salesPersonResponse.message && salesPersonResponse.message.length > 0) {
    //                                             const salesPersonData = salesPersonResponse.message[0];

    //                                             // Checking if the employee already exists in the sales_person_list
    //                                             const isDuplicate = frm.doc.sales_person_list.some(row => row.employee_id === data.name);

    //                                             if (!isDuplicate) {

    //                                                 var child = frm.add_child('sales_person_list');
    //                                                 frappe.model.set_value(child.doctype, child.name, 'employee_id', data.name);
    //                                                 frappe.model.set_value(child.doctype, child.name, 'sales_person_name', salesPersonData.name);
    //                                                 frm.refresh_field('sales_person_list');
    //                                             }
    //                                         }
    //                                     }
    //                                 });
    //                             }
    //                         });
    //                     }
    //                 }
    //             });
    //         });
    //     } else {
    //         frm.remove_custom_button(__("Fetch Sales Person"));
    //     }
    // },
});

function processWeeksAndTargets(frm, Total_days, Total_Holiday_dates) {
    frappe.call({
        method: "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.get_weeks_with_dates",
        args: {
            dates_str: Total_days,
            holiday_list: Total_Holiday_dates,
            from_date: frm.doc.from_date,
            to_date: frm.doc.to_date
        },
        callback: (r) => {
            let Weeks_based_on_from_to = r.message.weeks;
            // Ensure calculate_targets runs even if item_target_table is empty or lead_target is missing
            if (!frm.doc.item_target_table || frm.doc.item_target_table.length === 0) {
                frappe.call({
                    method: "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.calculate_targets",
                    args: {
                        dates_info: JSON.stringify(Weeks_based_on_from_to),
                        daily_quantity: 0,
                        current_date: frm.doc.from_date,
                        end_date: frm.doc.to_date,
                        lead_target: frm.doc.lead_target || 0,
                        uom: '',
                        itemGroup: '',
                        sales_person: frm.doc.sales_person,
                    },
                });
            } else {
                // If item_target_table is populated, process each row
                frm.doc.item_target_table.forEach(row => {
                    frappe.call({
                        method: "padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.calculate_targets",
                        args: {
                            dates_info: JSON.stringify(Weeks_based_on_from_to),
                            daily_quantity: row.quantity || 0,
                            current_date: frm.doc.from_date,
                            end_date: frm.doc.to_date,
                            uom: row.uom,
                            lead_target: frm.doc.lead_target || 0,
                            itemGroup: row.item_group || '',
                            sales_person: frm.doc.sales_person
                        },
                    });
                });
            }
        }
    });
}