// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt
frappe.query_reports["Target Vs Achieved"] = {
    "filters": [
        {
            "label": "Company",          // Correctly use "label" (lowercase)
            "fieldname": "company",      // Use proper quotation marks around values
            "fieldtype": "Link",
            "options": "Company"         // Ensure options are wrapped in quotes
        },
        {
            "label": "Sales Person",     // Add filter for Sales Person
            "fieldname": "sales_person",
            "fieldtype": "Link",
            "options": "Sales Person"
        },
        {
            "label": "Item Group",       // Add filter for Item Group
            "fieldname": "item_group",
            "fieldtype": "Link",
            "options": "Item Group"
        },
        {
            "label": "Status",            // Add filter for Status
            "fieldname": "status",
            "fieldtype": "Select",        // Correct the field type to "Select"
            "options": ["", "Achieved", "Not Achieved"], // Add an empty option for all statuses
            "default": ""                // Set default value if needed (optional)
        }
    ]
};
