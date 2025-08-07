frappe.ui.form.on("Document Record", {
    onload: function(frm) {
        if (frm.doc.documents_name) {
            set_issue_expiry_field_properties(frm);
        }
    },

    refresh: function(frm) {
        if (frm.doc.documents_name) {
            set_issue_expiry_field_properties(frm);
        }

        frm.set_query("documents_name", function() {
            const linked_doctypes = frm.doc.links.map(row => row.link_doctype);

            return {
                query: "padmavati_crm.public.py.vehicle_log.custom_kyc_documents_query",
                filters: {
                    linked_doctypes: linked_doctypes
                }
            };
        });
    },

    documents_name: function(frm) {
        set_issue_expiry_field_properties(frm);
    }
});

// Realtime listener - place OUTSIDE frappe.ui.form.on
frappe.realtime.on('document_record_attachment_uploaded', function(data) {
    console.log(data)
    if (cur_frm && cur_frm.doc.doctype === "Document Record" && cur_frm.doc.name === data.docname) {
        cur_frm.reload_doc();
    }
});

// Extracted function for DRY code
function set_issue_expiry_field_properties(frm) {
    if (frm.doc.documents_name) {
        frappe.db.get_value("Documents", frm.doc.documents_name, "has_expiry")
            .then(r => {
                const has_expiry = r.message.has_expiry;

                // frm.set_df_property("issue_date", "reqd", has_expiry);
                frm.set_df_property("expiry_date", "reqd", has_expiry);

                // frm.set_df_property("issue_date", "hidden", !has_expiry);
                frm.set_df_property("expiry_date", "hidden", !has_expiry);

                frm.refresh_field("issue_date");
                frm.refresh_field("expiry_date");
            });
    } else {
        frm.set_df_property("issue_date", "reqd", 0);
        frm.set_df_property("expiry_date", "reqd", 0);

        frm.set_df_property("issue_date", "hidden", 1);
        frm.set_df_property("expiry_date", "hidden", 1);

        frm.refresh_field("issue_date");
        frm.refresh_field("expiry_date");
    }
}
