frappe.ui.form.on("Vehicle", {
    refresh: function(frm) {
        frm.trigger("custom_document_list");
    },

    custom_document_list: function(frm) {
        frappe.call({
            method: "padmavati_crm.public.py.vehicle_log.get_document_records_for_vehicle",
            args: {
                vehicle_name: frm.doc.name
            },
            callback: function(r) {
                if (r.message) {
                    console.log(r.message);
                    let html = `
                        <div style="margin-top: 10px;">
                            <h4>Document Records</h4>
                            <div style="display: flex; flex-wrap: wrap; gap: 10px;">`;
    
                    r.message.forEach(function(record) {
                        html += `
                            <div style="
                                border: 1px solid #d1d8dd; 
                                border-radius: 5px; 
                                padding: 10px; 
                                margin: 10px;
                                width: 250px;
                                background-color: #f9f9f9;
                            ">`;
    
                        // Show all images
                        if (record.attachments && record.attachments.length > 0) {
                            html += `<div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px;">`;
                            record.attachments.forEach(function(file) {
                                html += `
                                    <img src="${file.file_url}" alt="${file.file_name || 'Attachment'}"
                                        style="max-width:100%;max-height:100px;border-radius:4px;">
                                `;
                            });
                            html += `</div>`;
                        }
    
                        html += `
                                <h5 style="margin-top:0;margin-bottom:5px;">
                                    <a href="/app/document-record/${record.name}" target="_blank">
                                        ${record.documents_name || "Untitled"}
                                    </a>
                                </h5>
                                <p style="margin: 0;">
                                    <strong>Number:</strong> ${record.documet_number || "-"}
                                </p>
                                <p style="margin: 0;">
                                    <strong>Issue Date:</strong> ${record.issue_date || "-"}
                                </p>
                                <p style="margin: 0;">
                                    <strong>Expiry Date:</strong> ${record.expiry_date || "-"}
                                </p>
                                <p style="margin: 0;">
                                    <strong>Validity (months):</strong> ${record.validity_period_months || "-"}
                                </p>
                                <p style="margin: 0;">
                                    <strong>Status:</strong> ${record.status || "-"}
                                </p>
    
                                <button 
                                    style="
                                        margin-top:10px;
                                        padding:5px 10px;
                                        background-color:rgb(3, 3, 3);
                                        color: white;
                                        border: none;
                                        border-radius: 3px;
                                        cursor: pointer;
                                    "
                                    onclick="frappe.set_route('Form', 'Document Record', '${record.name}')"
                                >
                                    Edit
                                </button>
    
                            </div>
                        `;
                    });
    
                    html += `
                            </div>
                        </div>`;
    
                    frm.fields_dict.custom_document_list.$wrapper.html(html);
                }
            }
        });
    }
    
    
    
,        custom_add_document: function(frm) {
        frappe.call({
            method: "frappe.client.insert",
            args: {
                doc: {
                    doctype: "Document Record",
                    links: [
                        {
                            link_doctype: "Vehicle",
                            link_name: frm.doc.name,
                            link_title: frm.doc.name
                        }
                    ]
                }
            },
            callback: function(r) {
                if (!r.exc) {
                    frappe.set_route("Form", "Document Record", r.message.name);
                }
            }
        });
    }
});
