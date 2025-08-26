frappe.ui.form.on("Loyalty Program", {
  refresh: function (frm) {
    frm.add_custom_button("Assign Loyalty Program", function () {
      frappe.call({
        method: "padmavati_crm.public.py.loyalty_program.assign_custom_loyalty_now",
        args: { program_name: frm.doc.name },
        callback: function (r) {
          if (!r.exc) {
            frappe.msgprint(
              r.message || "Loyalty Program assigned successfully"
            );
          }
        },
      });
    });
  },
});
