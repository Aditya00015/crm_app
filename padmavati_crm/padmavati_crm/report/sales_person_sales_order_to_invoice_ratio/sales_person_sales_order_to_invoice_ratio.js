// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.query_reports['Sales Person Sales Order to Invoice ratio'] = {
  filters: [
    {
      fieldname: 'from_date',
      label: __('From Date'),
      fieldtype: 'Date',
      default: new Date().toISOString().split('T')[0],
      reqd: 1
    },
    {
      fieldname: 'to_date',
      label: __('To Date'),
      fieldtype: 'Date',
      default: new Date().toISOString().split('T')[0],
      reqd: 1
    },
    {
      fieldname: 'sales_person',
      label: __('Sales Person'),
      fieldtype: 'Link',
      options: 'Sales Person',
      default: ''
    },
    {
	fieldname: 'sales_order',
	label: __('Sales Order'),
	fieldtype: 'Link',
	options: 'Sales Order',
	default: ''
   },
   {
	fieldname: 'sales_invoice',
	label: __('Sales Invoice'),
	fieldtype: 'Link',
	options: 'Sales Invoice',
	default: ''
   }
  ]
}
