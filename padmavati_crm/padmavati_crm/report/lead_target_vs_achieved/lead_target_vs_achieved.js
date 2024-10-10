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
            fieldname: "from_date",
            label: __("From"),
            fieldtype: "Date",
            default: null,

        },
        {
            fieldname: "to_date",
            label: __("To"),
            fieldtype: "Date",
            default: null,
        },



    ],

};
