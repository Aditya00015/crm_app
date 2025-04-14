// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["daily target"] = {
    "filters": [
        {
            "fieldname": "sales_person_name",
            "label": __("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "default": "Aditya",  // Default to a specific sales person if needed
            "reqd": 1 // Required filter
        },
        {
            "fieldname": "date",
            "label": __("Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today(),  // Default to today's date
            "reqd": 1 // Required filter
        }
    ]
};
