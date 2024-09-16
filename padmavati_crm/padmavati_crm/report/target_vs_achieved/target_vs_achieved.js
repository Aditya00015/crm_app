// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Target Vs Achieved"] = {
    "filters": [
        {
            "label": "Sales Person",
            "fieldname": "sales_person",
            "fieldtype": "Link",
            "options": "Sales Person"
        },
        {
            "label": "Item Group",
            "fieldname": "item_group",
            "fieldtype": "Link",
            "options": "Item Group"
        },
        {
            "label": "Status",
            "fieldname": "status",
            "fieldtype": "Select",
            "options": ["Daily Qty", "Weekly Qty", "Monthly Qty"],
            "default": "Daily Qty"
        },
        {
            "label": "Type",
            "fieldname": "type",
            "fieldtype": "Select",
            "options": ["", "Sales Order", "Lead"],  // Blank option is the first item
            "default": ""  // Set the default to the blank option
        }
    ],
};
