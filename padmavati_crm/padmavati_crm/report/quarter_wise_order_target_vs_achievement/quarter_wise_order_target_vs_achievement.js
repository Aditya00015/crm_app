// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Quarter Wise Order Target Vs Achievement"] = {
"filters": [
        {
            fieldname: "quarter",
            label: __("Quarter"),
            fieldtype: "Select",
            reqd: 1,
            options: [
                { value: 1, label: __("Q1 (Jan - Mar)") },
                { value: 2, label: __("Q2 (Apr - Jun)") },
                { value: 3, label: __("Q3 (Jul - Sep)") },
                { value: 4, label: __("Q4 (Oct - Dec)") },
            ],
            default: Math.floor(new Date().getMonth() / 3) + 1, // Default current quarter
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
            fieldname: "company",
            label: __("Company"),
            fieldtype: "Link",
            options: "Company",
            default: frappe.defaults.get_user_default("Company"),
            reqd: 1,
        },
        {
            fieldname: "team_details",
            label: __("Team Members"),
            fieldtype: "Check",
        },
    ]
};

function get_years() {
    const currentYear = new Date().getFullYear();
    const yearOptions = [];
    for (let year = currentYear - 5; year <= currentYear + 5; year++) {
        yearOptions.push({ value: year, label: year.toString() });
    }
    return yearOptions;
}