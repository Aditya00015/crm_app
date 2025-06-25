// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on('Return Request', {

  refresh (frm) {
    frm.fields_dict['items'].grid.wrapper.find('.grid-add-row').hide()
    if (
      frm.doc.workflow_state == 'Return Requested' ||
      frm.doc.workflow_state == ''
    ) {
      frm.add_custom_button(
        __('Delivery Note'),
        function () {
          if (!frm.doc.customer) {
            frappe.throw({
              title: __('Mandatory'),
              message: __('Please Select a Customer')
            })
          }
          erpnext.utils.map_current_doc({
            method:
              'padmavati_crm.padmavati_crm.doctype.return_request.return_request.get_delivery_note',
            source_doctype: 'Delivery Note',
            target: frm,
            date_field: 'posting_date',
            setters: {
              customer: frm.doc.customer
            },
            get_query_filters: {
              docstatus: 1,
              is_return: 0,
              per_billed: ['>', 0],
              company: frm.doc.company
            }
          })
        },
        __('Get Items From')
      )
    }

    let user_email = frappe.session.user_email

    if (frm.is_new()) {
      if (
        !frm.doc.sales_person &&
        frappe.session.logged_in_user !== 'Administrator'
      ) {
        // Fetch employee details based on user_email
        frappe.db
          .get_value('Employee', { user_id: user_email }, [
            'name',
            'employee_name'
          ])
          .then(response => {
            let employee = response.message

            if (!employee) {
              frappe.throw('No employee found for the logged-in user.')
              return
            }

            // Fetch sales person details based on employee
            return frappe.db.get_value(
              'Sales Person',
              { employee: employee.name },
              ['name', 'custom_employee_designation', 'parent_sales_person']
            )
          })
          .then(response => {
            let sales_person = response.message

            if (!sales_person) {
              frappe.throw('No sales person found for the employee.')
              return
            }

            // Set custom sales person field value
            frm.set_value('sales_person', sales_person.name)
            frm.set_value('approver', sales_person.parent_sales_person)
            frm.refresh_field('sales_person')
          })
          .catch(err => {
            console.error(err)
          })
      } else {
        // If the logged-in user is Administrator, set default value for sales_person
        // frm.set_value('sales_person', '')
        // frm.refresh_field('sales_person')
      }
    }
  }
})

frappe.ui.form.on('Return Request Items', {
  item_code: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn]
    if (!row.item_code) return

    frappe.call({
      method:
        'padmavati_crm.padmavati_crm.doctype.return_request.return_request.get_custom_item_details',
      args: {
        item_code: row.item_code
        // company: frm.doc.company,
        // customer: frm.doc.customer
      },
      callback: function (r) {
        if (r.message) {
          console.log(r.message)
          frappe.model.set_value(cdt, cdn, 'qty', r.message.qty)
          frappe.model.set_value(cdt, cdn, 'uom', r.message.uom)
          frappe.model.set_value(cdt, cdn, 'rate', r.message.rate)
          frappe.model.set_value(cdt, cdn, 'amount', r.message.amount)

          // Recalculate amount if qty already entered
          if (row.qty) {
            frappe.model.set_value(cdt, cdn, 'amount', row.qty * r.message.rate)
          }
        }
      }
    })
  },

  qty: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn]
    if (row.qty && row.rate) {
      frappe.model.set_value(cdt, cdn, 'amount', row.qty * row.rate)
    }
  },

  uom: function (frm, cdt, cdn) {
    let row = locals[cdt][cdn]
    if (!row.item_code || !row.uom) return

    // Fetch rate for new UOM
    frappe.call({
      method:
        'padmavati_crm.padmavati_crm.doctype.return_request.return_request.get_custom_item_details',
      args: {
        item_code: row.item_code,
        uom: row.uom
      },
      callback: function (r) {
        if (r.message) {
          frappe.model.set_value(cdt, cdn, 'rate', r.message.rate)
          if (row.qty) {
            frappe.model.set_value(cdt, cdn, 'amount', row.qty * r.message.rate)
          }
        }
      }
    })
  }
})
