frappe.query_reports["Lead Vs Order Ratio"] = {
    "filters": [
        {
            "fieldname": "from_date",
            "label": __("From Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today(),
            "reqd": 1
        },
        {
            "fieldname": "to_date",
            "label": __("To Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today(),
            "reqd": 1
        },
        {
            "fieldname": "sales_person",
            "label": __("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "reqd": 0  
        },
        {
            "fieldname": "designation",
            "label": __("Designation"),
			"fieldtype": "Link",
            "options": "Designation",
            "reqd": 0  
        },
        {
            "fieldname": "team_details",
            "label": __("Team Members"),
            "fieldtype": "Check",
        },
    ]
};