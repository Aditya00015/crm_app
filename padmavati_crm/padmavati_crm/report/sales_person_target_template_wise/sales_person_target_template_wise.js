// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

const month = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
frappe.query_reports["Sales person target template wise"] = {
	filters: [
		{
			fieldname: "years",
			label: __("Year"),
			fieldtype: "Select",
			options: "2024\n2025\n2026\n2027\n2028\n2029\n2030",
			default: parseInt(new Date().getFullYear()),
			reqd: 1,
		},
		{
			fieldname: "months",
			label: __("Month"),
			fieldtype: "Select",
			options: "January\nFebruary\nMarch\nApril\nMay\nJune\nJuly\nAugust\nSeptember\nOctober\nNovember\nDecember\nCustom",
			default: month[new Date().getMonth()],
			reqd: 1,
		},
		{
			fieldname: "sales_person",
			label: __("Sales Person"),
			fieldtype: "Link",
			options: "Sales Person",
			default: "",
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: `${new Date().getFullYear()}-${("0" + (new Date().getMonth() + 1)).slice(-2)}-01`,
			depends_on: "eval: doc.months == 'Custom'",
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: `${new Date().getFullYear()}-${("0" + (new Date().getMonth() + 1)).slice(-2)}-01`,
			depends_on: "eval: doc.months == 'Custom'",
			reqd: 1,
		}
	],
	initial_depth: 0,
	formatter: function (value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		column.align = "center";
		if (data.parent_row) {
			value = $(`<span>${value}</span>`);
			var $value = $(value).css("font-weight", "bold");
			value = $value.wrap("<p></p>").parent().html();
		}
		return value;
	},
};

