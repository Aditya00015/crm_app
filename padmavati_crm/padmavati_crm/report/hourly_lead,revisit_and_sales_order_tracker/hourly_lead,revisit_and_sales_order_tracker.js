// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Hourly Lead,Revisit and Sales Order Tracker"] = {
	"filters": [
		{
            fieldname: "sales_person",
            label: __("Sales Person"),
            fieldtype: "Link",
            options: "Sales Person",
        },
        {
            fieldname: "from_date",
            label: __("Date"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 0,
        },
        // {
        //     fieldname: "to_date",
        //     label: __("To Date"),
        //     fieldtype: "Date",
        //     default: frappe.datetime.get_today(),
        //     reqd: 0,
        // },

	]
};
