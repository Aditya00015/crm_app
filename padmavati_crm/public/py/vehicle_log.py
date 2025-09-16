from hrms.hr.doctype.vehicle_log.vehicle_log import VehicleLog as ERPNextVehicleLog
import frappe
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


class CustomVehicleLog(ERPNextVehicleLog):
    def on_submit(self):
        super().on_submit()

        # Then add your custom logic to update last_service_date
        if self.service_detail:
            # Assuming service_detail has a field 'service_date'
            # Get the latest service date from child table
            # latest_service_date = None
            # for row in self.service_detail:
            #     if row.service_date:
            #         if not latest_service_date or self.creation > latest_service_date:
            #             latest_service_date = self.creation

            # if latest_service_date:
            # Update the Vehicle doctype's last_service_date field
            frappe.db.set_value(
                "Vehicle", self.license_plate, "custom_last_service_date", self.creation
            )


@frappe.whitelist()
def get_document_records_for_vehicle(doctype, vehicle_name):
    records = frappe.db.sql(
        """
        SELECT 
            dr.name, 
            dr.creation, 
            dr.modified,
            dr.documents_name,
            dr.documet_number,
            dr.issue_date,
            dr.expiry_date
        FROM `tabDocument Record` dr
        JOIN `tabDynamic Link` dl ON dl.parent = dr.name
        WHERE dl.link_doctype = %s AND dl.link_name = %s
        """,
        values=(doctype, vehicle_name),  
        as_dict=True,
    )

    for record in records:
        attachments = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "Document Record",
                "attached_to_name": record["name"],
            },
            fields=["file_name", "file_url"],
        )
        record["attachments"] = attachments

    return records


@frappe.whitelist()
def get_documents(doctype):
    return frappe.db.sql(
        """
        SELECT kd.name 
        FROM `tabDocuments` kd
        JOIN `tabGlobal Search DocType` uf ON uf.parent = kd.name
        WHERE uf.document_type = %s
    """,
        (doctype,),
        as_dict=True,
    )


@frappe.whitelist()
def custom_kyc_documents_query(doctype, txt, searchfield, start, page_len, filters):
    linked_doctypes = filters.get("linked_doctypes", [])

    if isinstance(linked_doctypes, str):
        linked_doctypes = frappe.parse_json(linked_doctypes)

    if not linked_doctypes:
        return []

    return frappe.db.sql(
        """
        SELECT kd.name
        FROM `tabDocuments` kd
        JOIN `tabGlobal Search DocType` uf ON uf.parent = kd.name
        WHERE uf.document_type IN (%s)
        AND kd.name LIKE %s
        LIMIT %s OFFSET %s
    """
        % (", ".join(["%s"] * len(linked_doctypes)), "%s", "%s", "%s"),
        tuple(linked_doctypes) + ("%%%s%%" % txt, page_len, start),
    )


@frappe.whitelist()
def create_html_custom_field(doctype_name, insert_after=None):
    meta = frappe.get_meta(doctype_name)
    fields = meta.fields

    # Determine where to insert new tab: after provided field or at the end
    last_fieldname = insert_after or (fields[-1].fieldname if fields else None)

    new_tab_fieldname = "dynamic_tab_section"
    html_fieldname = "dynamic_html"

    custom_fields = {doctype_name: []}

    # ✅ 1. Always create a new Tab Break named "Dynamic Tab"
    if not frappe.db.exists("Custom Field", {"dt": doctype_name, "fieldname": new_tab_fieldname}):
        custom_fields[doctype_name].append(
            dict(
                fieldname=new_tab_fieldname,
                label="Documents",
                fieldtype="Tab Break",
                insert_after=last_fieldname,
                collapsible=1,
            )
        )

    # ✅ 2. Add HTML field under this new tab
    if not frappe.db.exists("Custom Field", {"dt": doctype_name, "fieldname": html_fieldname}):
        custom_fields[doctype_name].append(
            dict(
                fieldname=html_fieldname,
                label="Documents HTML",
                fieldtype="HTML",
                insert_after=new_tab_fieldname,
                options=f'<div><p style="color: blue;">Dynamic HTML Field Created in {doctype_name}</p></div>',
            )
        )

    # ✅ 3. Create fields if any pending
    if custom_fields[doctype_name]:
        create_custom_fields(custom_fields)
        return f"Dynamic tab and HTML field created successfully in {doctype_name}."

    return f"Dynamic tab and HTML field already exist in {doctype_name}."



@frappe.whitelist()
def remove_deleted_fields(docname, current_used_for=None):
    """
    Removes the dynamic HTML field and Client Script for document types removed from the child table.
    """
    doc = frappe.get_doc("Documents", docname)
    old_doc = frappe.get_doc(doc.doctype, docname)

    old_used_for = {row.document_type for row in old_doc.get("used_for")}
    current_used_for = set(current_used_for) if current_used_for else set()

    removed = old_used_for - current_used_for

    for doctype_name in removed:
        fieldname = "dynamic_html"
        tab_section = "dynamic_tab_section"
        script = "CustomDocumentList"
        custom_field_name = f"{doctype_name}-{fieldname}"
        dynamic_section = (f"{doctype_name}-{tab_section}",)
        dynamic_script = f"{doctype_name}-{script}"

        if frappe.db.exists("Custom Field", custom_field_name):
            frappe.delete_doc("Custom Field", custom_field_name, force=True)
            frappe.delete_doc("Custom Field", dynamic_section, force=True)
            frappe.delete_doc("Client Script", dynamic_script, force=True)

            frappe.clear_cache(doctype=doctype_name)
            # frappe.msgprint(f"Deleted field '{fieldname}' from '{doctype_name}'.")

        else:
            pass
            # frappe.msgprint(f"Custom Field '{custom_field_name}' not found.")

        client_script_name = f"{doctype_name}-DynamicHTML"

        if frappe.db.exists("Client Script", client_script_name):
            frappe.delete_doc("Client Script", client_script_name, force=True)
            # frappe.msgprint(f"Deleted Client Script '{client_script_name}' for '{doctype_name}'.")
        else:
            pass
            # frappe.msgprint(f"Client Script '{client_script_name}' not found.")

    return "Removed fields and client scripts for deleted child rows."
@frappe.whitelist()
def save_document_record(doc_name=None, data=None, attachments=None, attached_doctype=None, attached_docname=None):
    print("\n\n\n\n",data,attachments)
    """
    Save Document Record and add attachments properly.
    """
    import json
    data = json.loads(data or '{}')
    attachments = json.loads(attachments or '[]')

    if doc_name:
        doc = frappe.get_doc("Document Record", doc_name)
    else:
        doc = frappe.new_doc("Document Record")

    # populate fields
    for k, v in data.items():
        if doc.meta.get_field(k):
            doc.set(k, v)

    # link back to originating record if passed
    if attached_doctype and attached_docname:
        doc.link_doctype = attached_doctype
        doc.link_name = attached_docname

    # Save parent first (to get doc.name)
    doc.save(ignore_permissions=True)

    # --- Clear and re-add attachments ---
    if attachments:
        
        
            # normalize file_url
            

        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_url": attachments,
            "attached_to_doctype": doc.doctype,
            "attached_to_name": doc.name,
            "is_private": 0
        })
        file_doc.insert(ignore_permissions=True)

            # doc.append("attachments", {
            #     "file_url": file_url,
            #     "file_name": file_url.split("/")[-1]
            # })

        doc.save(ignore_permissions=True)
        frappe.db.commit()


    return doc.name


@frappe.whitelist()
def create_dynamic_client_script(doctype_name):
    script_name = f"{doctype_name}-CustomDocumentList"

    if frappe.db.exists("Client Script", {"name": script_name}):
        return f"Client Script already exists for {doctype_name}"

    # JS for Client Script
    script_content = f"""
frappe.ui.form.on('{doctype_name}', {{
    refresh(frm) {{
        frm.trigger('dynamic_html');
    }},

    dynamic_html(frm) {{
        if (!frm.fields_dict.dynamic_html) {{
            console.log("dynamic_html field does not exist. Skipping logic.");
            return;
        }}

        frappe.call({{
            method: "padmavati_crm.public.py.vehicle_log.get_document_records_for_vehicle",
            args: {{
                doctype: frm.doc.doctype,
                vehicle_name: frm.doc.name
            }},
            callback: function(r) {{
                if (r.message) {{
                    let html = `
                        <div style="margin-top:10px;">
                            <h4>Document Records</h4>
                            <div style="display:flex;flex-wrap:wrap;gap:10px;">`;

                    r.message.forEach(function(record) {{
                        html += `
                            <div style="
                                border:1px solid #d1d8dd;
                                border-radius:5px;
                                padding:10px;
                                width:250px;
                                background-color:#f9f9f9;
                            ">`;

                        // attachments
                        if (record.attachments && record.attachments.length > 0) {{
                            html += `<div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px;">`;
                            record.attachments.forEach(function(file) {{
                                html += `<img src="${{file.file_url}}" alt="${{file.file_name}}" style="max-width:100%;max-height:100px;border-radius:4px;">`;
                            }});
                            html += `</div>`;
                        }}

                        html += `
                            <h5 style="margin-top:0;margin-bottom:5px;">
                                <a href="/app/document-record/${{record.name}}" target="_blank">
                                    ${{record.documents_name || "Untitled"}}
                                </a>
                            </h5>`;

                        if (record.documet_number) html += `<p><strong>Number:</strong> ${{record.documet_number}}</p>`;
                        if (record.issue_date) html += `<p><strong>Issue Date:</strong> ${{record.issue_date}}</p>`;
                        if (record.expiry_date) html += `<p><strong>Expiry Date:</strong> ${{record.expiry_date}}</p>`;
                        if (record.workflow_state) html += `<p><strong>Status:</strong> ${{record.workflow_state}}</p>`;

                        html += `
                                <button 
                                    style="
                                        margin-top:10px;
                                        padding:5px 10px;
                                        background-color:#000;
                                        color:#fff;
                                        border:none;
                                        border-radius:3px;
                                        cursor:pointer;
                                    "
                                    onclick="open_document_dialog('${{record.name}}', '${doctype_name}')"
                                >
                                    Edit
                                </button>
                            </div>`;
                    }});

                    html += `</div></div>`;
                    frm.fields_dict.dynamic_html.$wrapper.html(html);
                }}
            }}
        }});
    }}
}});

// global function to open dialog
window.open_document_dialog = function(docname, doctype_name) {{
    let d = new frappe.ui.Dialog({{
        title: docname ? "Edit Document Record" : "New Document Record",
        fields: [
            {{fieldtype: "Data", fieldname: "documents_name", label: "Document Name", reqd:1}},
            {{fieldtype: "Data", fieldname: "documet_number", label: "Number"}},
            {{fieldtype: "Date", fieldname: "issue_date", label: "Issue Date"}},
            {{fieldtype: "Date", fieldname: "expiry_date", label: "Expiry Date"}},
            {{fieldtype: "Select", fieldname: "workflow_state", label: "Status", options:"Active\\nExpired\\nPending"}},
            // Attach — will directly link file to the parent record
            {{fieldtype: "Attach", fieldname: "attachments", label: "Attachments", reqd:0, multiple:1,
              options: cur_frm.doctype + "," + cur_frm.doc.name }}
        ],
        primary_action_label: "Save",
        primary_action(values) {{
            frappe.call({{
                method: "padmavati_crm.public.py.vehicle_log.save_document_record",
                args: {{
                    doc_name: docname,
                    attached_doctype: cur_frm.doctype,
                    attached_docname: cur_frm.doc.name,
                    data: JSON.stringify(values),
                    attachments: JSON.stringify(values.attachments || [])
                }},
                callback: function(r) {{
                    if (!r.exc) {{
                        frappe.msgprint("Document Record saved");
                        d.hide();
                        cur_frm.trigger('dynamic_html');
                    }}
                }}
            }});
        }}
    }});

    if (docname) {{
        frappe.db.get_doc("Document Record", docname).then(function(doc) {{
            d.set_values(doc);
        }});
    }}

    d.show();
}};
"""

    script_doc = frappe.new_doc("Client Script")
    script_doc.dt = doctype_name
    script_doc.script_type = "Client"
    script_doc.script = script_content
    script_doc.name = script_name
    script_doc.enabled = 1
    script_doc.insert(ignore_permissions=True)

    return f"Dynamic Client Script created for {doctype_name}"

# def create_document_records_generic(doc, method):
#     documents = get_documents(doc.doctype)
#     if not documents:
#         return

#     for d in documents:
#         document_name = d["name"]

#         existing_record = frappe.db.sql("""
#             SELECT dr.name
#             FROM `tabDocument Record` dr
#             JOIN `tabDynamic Link` dl ON dl.parent = dr.name
#             WHERE dr.documents_name = %s
#             AND dl.link_doctype = %s
#             AND dl.link_name = %s
#             LIMIT 1
#         """, (document_name, doc.doctype, doc.name), as_dict=True)

#         if existing_record:
#             print(f"Document Record already exists: {existing_record[0].name}")
#             continue

#         new_doc = frappe.new_doc("Document Record")
#         new_doc.documents_name = document_name
#         new_doc.workflow_state="Pending"
#         new_doc.append("links", {"link_doctype": doc.doctype, "link_name": doc.name})
#         new_doc.insert(ignore_permissions=True)
#         print(f"Created Document Record: {new_doc.name}")

def create_document_records_generic(doc, method):
    documents = get_documents(doc.doctype)
    if not documents:
        return

    doctype_group_field_map = {
        "Customer": "customer_group",
        "Lead": "lead_group",
        "KYC Verification": "group"
    }

    group_field = doctype_group_field_map.get(doc.doctype)
    customer_group = getattr(doc, group_field, None) if group_field else None

    for d in documents:
        document_name = d["name"]

        if customer_group:
            document_customer_groups = frappe.get_all(
                'Warehouse Customer Group',
                filters={
                    'parent': document_name,
                    'parenttype': 'Documents',
                    'parentfield': 'customer_group'
                },
                fields=['customer_group']
            )

            document_customer_groups_list = [entry.customer_group for entry in document_customer_groups]

            if customer_group not in document_customer_groups_list:
                print(f"Skipping document {document_name} as customer group {customer_group} not matched")
                continue

        existing_record = frappe.db.sql("""
            SELECT dr.name
            FROM `tabDocument Record` dr
            JOIN `tabDynamic Link` dl ON dl.parent = dr.name
            WHERE dr.documents_name = %s
            AND dl.link_doctype = %s
            AND dl.link_name = %s
            LIMIT 1
        """, (document_name, doc.doctype, doc.name), as_dict=True)

        if existing_record:
            print(f"Document Record already exists: {existing_record[0].name}")
            continue

        new_doc = frappe.new_doc("Document Record")
        new_doc.documents_name = document_name
        new_doc.workflow_state = "Pending"
        new_doc.append("links", {"link_doctype": doc.doctype, "link_name": doc.name})
        new_doc.insert(ignore_permissions=True)
        print(f"Created Document Record: {new_doc.name}")
