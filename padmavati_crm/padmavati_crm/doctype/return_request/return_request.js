// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Return Request", {
// 	refresh(frm) {

// 	},
// });

// frappe.ui.form.on('Delivery Note Item', {
//   item_code: function (frm, cdt, cdn) {
//     let row = locals[cdt][cdn];

//     if (!row.item_code) return;
//     console.log(frm.doc);

//     frappe.call({
//       method: 'erpnext.stock.get_item_details.get_item_details',
//       args: {
//         // Important: pass the full parent doc
//         // doc: frm.doc,
//         args: {
//           item_code: row.item_code,
//           company: frm.doc.company,
//           customer: frm.doc.customer,
//           doctype: frm.doc.doctype,
//           child_doctype: frm.doc.doctype + " Item",
//         //   currency: frm.doc.currency,
//         //   transaction_date: frm.doc.posting_date,
//         }
//       },
//       callback: function (r) {
//         if (r.message) {
//           frappe.model.set_value(cdt, cdn, 'item_name', r.message.item_name);
//           frappe.model.set_value(cdt, cdn, 'uom', r.message.uom);
//           frappe.model.set_value(cdt, cdn, 'stock_uom', r.message.stock_uom);
//           frappe.model.set_value(cdt, cdn, 'description', r.message.description);
//           frappe.model.set_value(cdt, cdn, 'rate', r.message.price_list_rate);
//           frappe.model.set_value(cdt, cdn, 'conversion_factor', r.message.conversion_factor);
//         }
//       }
//     });
//   }
// });
