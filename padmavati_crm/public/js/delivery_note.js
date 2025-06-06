frappe.ui.form.on('Delivery Note', {
  refresh: function (frm) {
    if (frm.doc.per_billed > 0 & frm.doc.is_return == 0) {
      frm.add_custom_button(
        __('Return Request'),
        function () {
          if (!frm.doc.items || frm.doc.items.length === 0) {
            frappe.msgprint('No items available to return.')
            return
          }

          const dialog = new frappe.ui.Dialog({
            title: 'Select Items to Return',
            fields: [
              {
                label: 'Items to Return',
                fieldname: 'items',
                fieldtype: 'Table',
                cannot_add_rows: true,
                in_place_edit: true,
                data: frm.doc.items.map(item => ({
                  item_code: item.item_code,
                  item_name: item.item_name,
                  uom: item.uom,
                  conversion_factor: item.conversion_factor,
                  stock_uom: item.stock_uom,
                  max_qty: item.qty,
                  qty: item.qty
                })),
                fields: [
                  {
                    fieldtype: 'Data',
                    fieldname: 'item_name',
                    label: 'Item Name',
                    read_only: 1,
                    in_list_view: 1,
                    columns: 3
                  },
                  {
                    fieldtype: 'Float',
                    fieldname: 'qty',
                    in_list_view: 1,
                    columns: 3,
                    label: 'Qty',
                    reqd: 1
                  },
                  {
                    fieldtype: 'Float',
                    fieldname: 'max_qty',
                    label: 'Max Qty',
                    read_only: 1,
                    in_list_view: 1,
                    columns: 3
                  }
                ]
              }
            ],
            size: 'large',
            primary_action_label: 'Confirm',
            primary_action (values) {
              const selected_items = values.items || []

              const invalid = selected_items.find(row => row.qty > row.max_qty)
              if (invalid) {
                frappe.msgprint(
                  `Qty for item "${invalid.item_name}" cannot exceed ${invalid.max_qty}`
                )
                return
              }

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
        },
        __('Utilities')
      )
    }
  }
})
