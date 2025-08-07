frappe.ui.form.on('Documents', {
    refresh: function (frm) {
        console.log("ooooo",frm.doc)
    },
    validate: function(frm) {
        frm.doc.used_for = frm.doc.used_for.filter(row => row.document_type);

        frm.refresh_field('used_for');
        if (frm.doc.used_for && frm.doc.used_for.length > 0) {
            frm.doc.used_for.forEach(row => {
                if (!row.document_type) return;
        
                console.log("Processing child row document_type:", row.document_type);
        
                frappe.call({
                    method: "padmavati_crm.public.py.vehicle_log.create_html_custom_field",
                    freeze: true,
					freeze_message: __("Updating related documents, please wait..."),
                    args: {
                        doctype_name: row.document_type,
                        insert_after:row.custom_select_field
                    },
                    callback: function(r) {
                        if (r.message) {
                            // frappe.msgprint(r.message);
                        }
                    }
                });
        
                frappe.call({
                    method: "padmavati_crm.public.py.vehicle_log.create_dynamic_client_script",
                    freeze: true,
					freeze_message: __("Updating related documents, please wait..."),
                    args: {
                        doctype_name: row.document_type
                    },
                    callback: function(r) {
                        if (r.message) {
                            console.log("r", r.message);
                            // frappe.msgprint(r.message);
                        }
                    }
                });
                
            });
        
            // ✅ Removed fields cleanup
            const current_used_for = frm.doc.used_for
                .filter(row => row.document_type) // filter out blank rows
                .map(row => row.document_type);
        
            frappe.call({
                method: "padmavati_crm.public.py.vehicle_log.remove_deleted_fields",
                freeze: true,
				freeze_message: __("Updating related documents, please wait..."),
                args: {
                    docname: frm.doc.name,
                    current_used_for: current_used_for
                },
                callback: function(r) {
                    if (r.message) {
                        // frappe.msgprint(r.message);
                    }
                }
            });
        }
        
        
}
});

frappe.ui.form.on('Global Search DocType', {
    document_type: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (!row.document_type) return;

        console.log("Child row document_type changed:", row.document_type);

        frappe.model.with_doctype(row.document_type, function() {
            console.log(frappe.meta.get_docfields(row.document_type));
            let fields = frappe.meta.get_docfields(row.document_type)
                .filter(df => !['Section Break', 'Column Break', 'Tab Break'].includes(df.fieldtype))
                .map(df => `${df.fieldname}`);

            // ✅ Update select_field options dynamically
            frm.fields_dict.used_for.grid.update_docfield_property(
                'custom_select_field',
                'options',
                fields.join('\n')
            );

            frm.refresh_field('used_for');
        });

        if (["Customer", "Lead"].includes(row.document_type)) {
            frm.set_df_property('customer_group', 'reqd', 1);
        } else {
            frm.set_df_property('customer_group', 'reqd', 0);
        }

        frm.refresh_field('customer_group');
    }
});
