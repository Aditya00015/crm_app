frappe.ui.form.on("Reward Product Order", {

    refresh: function (frm) {
        console.log(self.customer_points);
    },
    customer_id: function(frm) {
        if (frm.doc.customer_id) {
            frappe.call({
                method: "padmavati_crm.padmavati_crm.doctype.reward_product_order.reward_product_order.get_customer_loyalty_points",
                args: {
                    customer: frm.doc.customer_id,
                    company: frm.doc.company
                },
                callback: function(r) {
                    frm.set_value("customer_points", r.message || 0);
                }
            });
        } else {
            frm.set_value("customer_points", 0);
        }
    }
});
