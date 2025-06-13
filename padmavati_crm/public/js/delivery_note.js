frappe.ui.form.on('Delivery Note', {
  refresh: function (frm) {
    if (frm.doc.per_billed > 0 & frm.doc.is_return == 0) {
    frm.add_custom_button(
      __('Return Request'),
      function () {
        // Step 1: Call backend to check if Return Request already exists
        frappe.call({
          method:
            'padmavati_crm.padmavati_crm.doctype.return_request.return_request.get_returned_qty_map',
          args: {
            delivery_note: frm.doc.name
          },
          callback: function (res) {
            const returned_qty_map = res.message || {}
            open_return_request_dialog(frm, returned_qty_map) // Pass map to dialog
          }
        })
      },
      __('Utilities')
    )
    }
  }
})

function open_return_request_dialog (frm, returned_qty_map = {}) {
  const dialog = new frappe.ui.Dialog({
    title: 'Select Items to Return',
    fields: [
      {
        label: 'Posting Date',
        fieldname: 'posting_date',
        fieldtype: 'Date',
         "reqd": 1,
      },
      {
        label: 'Posting Time',
        fieldname: 'posting_time',
        fieldtype: 'Time',
         "reqd": 1,
      },
       {
        label: '',
        fieldname: 'column_break',
        fieldtype: 'Column Break'
      },
      {
        label: 'Return Reason',
        fieldname: 'return_reason',
        fieldtype: 'Small Text',
      },
       {
        label: '',
        fieldname: 'section_break',
        fieldtype: 'Section Break'
      },
      {
        label: 'Items to Return',
        fieldname: 'items',
        fieldtype: 'Table',
        cannot_add_rows: true,
        in_place_edit: true,
        data: frm.doc.items.map(item => {
          const used_qty = returned_qty_map[item.item_code] || 0
          return {
            item_code: item.item_code,
            item_name: item.item_name,
            uom: item.uom,
            conversion_factor: item.conversion_factor,
            stock_uom: item.stock_uom,
            max_qty: item.qty - used_qty,
            qty: item.qty - used_qty,
            used_qty: used_qty,
            rate: item.rate,
            amount: item.amount,
            against_sales_order :item.against_sales_order
          }
        }),
        fields: [
          {
            fieldtype: 'Data',
            fieldname: 'item_name',
            label: 'Item Name',
            read_only: 1,
            in_list_view: 1
          },
          {
            fieldtype: 'Float',
            fieldname: 'used_qty',
            label: 'Used Qty',
            read_only: 1,
            in_list_view: 1
          },
          {
            fieldtype: 'Float',
            fieldname: 'qty',
            label: 'Qty',
            in_list_view: 1,
            reqd: 1
          },
          {
            fieldtype: 'Float',
            fieldname: 'max_qty',
            label: 'Max Qty',
            read_only: 1,
            in_list_view: 1
          }
        ]
      }
    ],
    size: 'large',
    primary_action_label: 'Confirm',
    primary_action (values) {
      let selected_items = values.items || []

      // Step 1: Filter items where qty > 0 and qty <= max_qty and max_qty > 0
      selected_items = selected_items.filter(
        row => row.qty > 0 && row.qty <= row.max_qty && row.max_qty > 0
      )

      // Step 2: If no valid items left after filter, show error
      if (selected_items.length === 0) {
        frappe.msgprint(
          'Please select at least one valid item with quantity greater than 0 and within allowed max quantity.'
        )
        return
      }

      // Step 3: Recalculate amount
      selected_items.forEach(row => {
        row.amount = row.qty * row.rate
        row.against_sales_order = row.against_sales_order
        row.posting_date = values.posting_date
        row.posting_time = values.posting_time
        row.return_reason = values.return_reason
        row.delivery_note = frm.doc.name
      })
      // Step 4: Create Return Request
      frappe.call({
        method:
          'padmavati_crm.padmavati_crm.doctype.return_request.return_request.create_return_request',
        args: {
          doctype_id: frm.doc.name,
          selected_items: selected_items
        },
        callback (res) {
          if (res.message) {
            frappe.msgprint(`Return Request ${res.message} created`)
            frappe.set_route('Form', 'Return Request', res.message)
          }
        }
      })

      dialog.hide()
    }
  })

  dialog.show()
}
