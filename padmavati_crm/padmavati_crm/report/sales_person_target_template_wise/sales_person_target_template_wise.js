// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Sales person target template wise"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
	],
	initial_depth: 0,
};
