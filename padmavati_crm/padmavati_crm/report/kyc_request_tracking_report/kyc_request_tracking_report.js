// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["KYC Request Tracking Report"] = {
	"filters": [
        {
            fieldname: "sales_person",
            label: __("Sales Person"),
            fieldtype: "Link",
            options: "Sales Person",
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 0,
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 0,
        },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: [
				"",
				"Requested",
				"Verified",
				"Reject",
				"Visit",
				"Completed"
			],
			default: ""
		}
		
       
		
    ],
};
