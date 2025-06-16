// Copyright (c) 2024, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on('Target Distribution', {
  onload: function (frm) {
    if (frm.is_new()) {
      frm.call('get_logged_in_details').then(() => {
        frm.refresh_field('sales_person')
        frm.refresh_field('designation')
      })
    }
  },
  refresh: function (frm) {
    const today = frappe.datetime.get_today()
    frm.fields_dict.from_date.datepicker.update({
      minDate: frappe.datetime.str_to_obj(today)
    })
  },
  from_date: function (frm) {
    if (frm.doc.from_date) {
      const next_day = frappe.datetime.add_days(frm.doc.from_date, 1)
      frm.fields_dict.to_date.datepicker.update({
        minDate: frappe.datetime.str_to_obj(next_day)
      })
    }
  }
})

frappe.ui.form.on('Sales Person and Item Distribution', {
  itemgroups_add: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn]
    row.target_to = frm.doc.target_to
    row.target_based_on = frm.doc.target_based_on
    if (row.target_to === 'Designation') {
      frm.fields_dict['itemgroups'].grid.get_field(
        'sales_person__designation'
      ).get_query = function () {
        return {
          filters: [['Designation', 'custom_is_salesperson', '=', 1]]
        }
      }
    } else if (row.target_to === 'Sales Person') {
      frm.fields_dict['itemgroups'].grid.get_field(
        'sales_person__designation'
      ).get_query = function () {
        return {
          filters: [['Sales Person', 'enabled', '=', 1]]
        }
      }
    }
  },
  brand: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn]
    if (row.target_based_on === 'Item') {
      frm.fields_dict['itemgroups'].grid.get_field(
        'item__item_group'
      ).get_query = function () {
        return {
          filters: [['Item', 'brand', '=', row.brand]]
        }
      }
    } else if (row.target_to === 'Item Group') {
      frm.fields_dict['itemgroups'].grid.get_field(
        'item__item_group'
      ).get_query = function () {
        return {
          filters: [['Item Group', 'brand', '=', row.brand]]
        }
      }
    }
  }
})
