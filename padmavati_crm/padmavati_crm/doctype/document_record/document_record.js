// Copyright (c) 2025, Sanskar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Document Record", {
    documents_name: function(frm) {
        if (frm.doc.documents_name) {
            frappe.db.get_value("KYC Documents", frm.doc.documents_name, "has_expiry")
                .then(r => {
                    const has_expiry = r.message.has_expiry;
                    
                    frm.set_df_property("issue_date", "reqd", has_expiry);
                    frm.set_df_property("expiry_date", "reqd", has_expiry);

                    frm.refresh_field("issue_date");
                    frm.refresh_field("expiry_date");
                });
            
        } else {
            // If documents_name is cleared, make fields non-mandatory
            frm.set_df_property("issue_date", "reqd", 0);
            frm.set_df_property("expiry_date", "reqd", 0);

            frm.refresh_field("issue_date");
            frm.refresh_field("expiry_date");
        }
    },
    refresh: function(frm) {
        frm.set_query("documents_name", function() {
            // Extract all link_doctype values from the child table
            const linked_doctypes = frm.doc.links.map(row => row.link_doctype);
    
            return {
                query: "padmavati_crm.public.py.vehicle_log.custom_kyc_documents_query",
                filters: {
                    linked_doctypes: linked_doctypes
                }
            };
        });
    }
    
});
