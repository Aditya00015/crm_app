// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports["Salesperson Order Target"] = {
  filters: [
    {
      fieldname: "view_type",
      label: "View Type",
      fieldtype: "Select",
      options: "\nDaily\nWeekly\nMonthly\nQuarterly\nYearly",
      default: "Daily",
    },
    {
      fieldname: "year",
      label: "Select Fiscal Year",
      fieldtype: "Link",
      options: "Fiscal Year",
      reqd: 1,
    },
    // {
    //   fieldname: "quarter",
    //   label: "Quarter",
    //   fieldtype: "Select",
    //   options: "\nQ1\nQ2\nQ3\nQ4",
    //   depends_on: "eval:doc.view_type == 'Quarterly'"
    // },
    {
      fieldname: "month",
      label: "Select Month",
      fieldtype: "Select",
      options:
        "\nJanuary\nFebruary\nMarch\nApril\nMay\nJune\nJuly\nAugust\nSeptember\nOctober\nNovember\nDecember",
      depends_on: "eval:doc.view_type == 'Weekly' || doc.view_type == 'Daily'",
      // default: "July"
    },
    // {
    //   fieldname: "sales_person",
    //   label: "Sales Person",
    //   fieldtype: "Link",
    //   options: "Sales Person"
    // },
    {
      fieldname: "employee",
      label: "Employee",
      fieldtype: "Link",
      options: "Employee",
    },
    {
      fieldname: "item_group",
      label: "Item Group",
      fieldtype: "Link",
      options: "Item Group",
    },
    {
      fieldname: "status",
      label: "Status",
      fieldtype: "Select",
      default: "Active",
      options: "\nActive\nLeft\nSuspended\nInactive",
    },
  ],
  onload: function (report) {
    let today = frappe.datetime.now_date(); // e.g. "2025-08-19"
    let monthIndex = parseInt(today.split("-")[1]); // 08 → 8
    let monthName = frappe.datetime
      .str_to_obj(today)
      .toLocaleString("default", { month: "long" });
    // e.g. "August"
    // Set filter
    report.set_filter_value("month", monthName);
    frappe.call({
      method: "frappe.client.get_value",
      args: {
        doctype: "Fiscal Year",
        filters: {
          year_start_date: ["<=", frappe.datetime.get_today()],
          year_end_date: [">=", frappe.datetime.get_today()],
        },
        fieldname: ["name"],
      },
      callback: function (r) {
        if (r.message) {
          report.set_filter_value("year", r.message.name);
        }
      },
    });
  },
  formatter: function(value, row, column, data, default_formatter) {
    value = default_formatter(value, row, column, data);

    if (value === "HO") {
      value = `<span style="background-color:#ffcccc; color:#d60000; font-weight:bold; padding:2px 6px; border-radius:4px;">${value}</span>`;
    } else if (value === "WO") {
      value = `<span style="background-color:#cce5ff; color:#004085; font-weight:bold; padding:2px 6px; border-radius:4px;">${value}</span>`;
    }

    return value;
  }
};