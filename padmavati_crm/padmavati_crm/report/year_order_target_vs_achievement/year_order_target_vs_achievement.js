// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Year Order Target Vs Achievement"] = {
	
    "filters": [
        {
            fieldname: "month",
            label: __("Month"),
            fieldtype: "Select",
            reqd: 1,
            options: [
                { value: 1, label: __("Jan") },
                { value: 2, label: __("Feb") },
                { value: 3, label: __("Mar") },
                { value: 4, label: __("Apr") },
                { value: 5, label: __("May") },
                { value: 6, label: __("June") },
                { value: 7, label: __("July") },
                { value: 8, label: __("Aug") },
                { value: 9, label: __("Sep") },
                { value: 10, label: __("Oct") },
                { value: 11, label: __("Nov") },
                { value: 12, label: __("Dec") },
            ],
            default: frappe.datetime.str_to_obj(frappe.datetime.get_today()).getMonth() + 1,
        },
        {
            fieldname: "year",
            label: __("Year"),
            fieldtype: "Select",
            options: get_years(),
            default: new Date().getFullYear(),
        },
        {
            fieldname: "sales_person",
            label: __("Sales Person"),
            fieldtype: "Link",
            options: "Sales Person",
        },
        {
            fieldname: "team_details",
            label: __("Team Members"),
            fieldtype: "Check",
            default: 1
        },
    ],
    onload: function (report) {
        getSalesPersonName(frappe.session.user, function (sales_person_name) {
            if (sales_person_name) {
                frappe.query_report.set_filter_value('sales_person', sales_person_name);
            }
        });
    },
};
function getSalesPersonName(SalesPersonEmailId, callback) {
    frappe.call({
        method: "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
        args: {
            "sales_person_id": SalesPersonEmailId
        },
        callback: function (r) {
            if (r.message) {
                callback(r.message.sales_person);
            } else {
                callback(null);
            }
        }
    });
}
function get_years() {
    const currentYear = new Date().getFullYear();
    const yearOptions = [];
    for (let year = currentYear - 5; year <= currentYear + 5; year++) {
        yearOptions.push({ value: year, label: year.toString() });
    }
    return yearOptions;
}
