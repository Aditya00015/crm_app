// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on('Credit Limit Settings', {
  setup (frm) {
    frm.set_query('designations', () => {
      return {
        filters: {
          custom_is_salesperson: ['=', 1]
        }
      }
    })
  }  
})
