// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Week Wise Lead Target Vs Achievement"] = {
	"filters": [
    {
        "fieldname": "month",
        "label": __("Month"),
        "fieldtype": "Select",
        "reqd": 1,
        "options": [
            { "value": 1, "label": __("Jan") },
            { "value": 2, "label": __("Feb") },
            { "value": 3, "label": __("Mar") },
            { "value": 4, "label": __("Apr") },
            { "value": 5, "label": __("May") },
            { "value": 6, "label": __("June") },
            { "value": 7, "label": __("July") },
            { "value": 8, "label": __("Aug") },
            { "value": 9, "label": __("Sep") },
            { "value": 10, "label": __("Oct") },
            { "value": 11, "label": __("Nov") },
            { "value": 12, "label": __("Dec") }
        ],
        "default": new Date().getMonth() + 1,
    },
    {
        "fieldname": "year",
        "label": __("Year"),
        "fieldtype": "Select",
        "options": Array.from({ length: 10 }, (_, i) => new Date().getFullYear() - i),
        "default": new Date().getFullYear(),
    },
    {
        "fieldname": "sales_person",
        "label": __("Sales Person"),
        "fieldtype": "Link",
        "options": "Sales Person",
    },
    {
        "fieldname": "company",
        "label": __("Company"),
        "fieldtype": "Link",
        "options": "Company",
        "default": frappe.defaults.get_user_default("Company"),
        "reqd": 1,
    },
    {
        "fieldname": "team_details",
        "label": __("Team Members"),
        "fieldtype": "Check",
    },
]

};