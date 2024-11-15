frappe.query_reports["Lead Target Vs Achieved"] = {
    "filters": [
        {
            "fieldname": "date",
            "label": __("Date"),
            "fieldtype": "Select",
            "options": "Today\nThis Week\nThis Month\nThis Quarter\nThis Year\nCustom",
            "default": "Today",
            "reqd": 1,
        },
        {
            "fieldname": "sales_person",
            "label": __("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "default": "",
            "reqd": 0
        },
        {
            fieldname: "team_details",
            label: __("Team Members"),
            fieldtype: "Check",
        },
        // {
        //     "fieldname": "from_date",
        //     "label": __("From"),
        //     "fieldtype": "Date",
        //     "depends_on": "eval:doc.date == 'Custom'"  
        // },
        // {
        //     "fieldname": "to_date",
        //     "label": __("To"),
        //     "fieldtype": "Date",
        //     "depends_on": "eval:doc.date == 'Custom'"  
        // },
        // {
        //     "fieldname": "item_group",
        //     "label": __("Item Group"),
        //     "fieldtype": "Link",
        //     "options": "Item Group",
        // },
        
    ],
};
