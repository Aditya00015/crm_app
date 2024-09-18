// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Lead Target Vs Achieved"] = {
    "filters": [
        {
            "fieldname": "date",
            "label": __("Date"),
            "fieldtype": "Select",
            "options": "Daily\nWeekly\nMonthly\nQuarterly\nYearly",
            "default": "Daily",  // Default to Weekly for this example
            "reqd": 1
        },
        {
            "fieldname": "sales_person",
            "label": __("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "default": "",
            "reqd": 0
        }
    ]
};
