frappe.ui.form.on("Employee", {
  ctc(frm) {
    if (frm.doc.ctc > 0.00) {
      frm.call("salesPersonOrderTarget")
    }
    if (frm.doc.ctc === null) {
      frm.set_value("custom_per_order_margin", 0);
      frm.refresh_field("custom_per_order_margin");
    }
  },
  designation(frm) {
    frm.call("fetchSundaysForSalesPerson")
  }
});


