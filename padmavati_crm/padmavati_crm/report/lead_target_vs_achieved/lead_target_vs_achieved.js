frappe.query_reports["Lead Target Vs Achieved"] = {
    "filters": [
        {
            "fieldname": "date",
            "label": __("Date"),
            "fieldtype": "Select",
            "options": "Today\nThis Week\nThis Month\nThis Quarter\nThis Year\nCustom",
            "default": "Today",
            "reqd": 1,
            "on_change": function() {
                var date_filter = frappe.query_report.get_filter_value('date');
                var from_date = frappe.query_report.get_filter('from_date');
                var to_date = frappe.query_report.get_filter('to_date');

                if (date_filter === 'Custom') {
                    from_date.df.hidden = 0;
                    to_date.df.hidden = 0;
                } else {
                    from_date.df.hidden = 1;
                    to_date.df.hidden = 1;
                    frappe.query_report.set_filter_value('from_date', null);
                    frappe.query_report.set_filter_value('to_date', null);
                }
                from_date.refresh();
                to_date.refresh();
            }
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
            hidden: 1,  
        },
        {
            fieldname: "to_date",
            label: __("To"),
            fieldtype: "Date",
            hidden: 1,  
        },
    ],
};
