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
            dr.expiry_status,
            dr.documents_name,
            dr.documet_number,
            dr.issue_date,
            dr.expiry_date,
            dr.validity_period_months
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


# @frappe.whitelist()
# def create_html_custom_field(doctype_name, insert_after=None):
#     meta = frappe.get_meta(doctype_name)
#     last_fieldname = meta.fields[-1].fieldname if meta.fields else None

#     section_fieldname = "dynamic_tab_section"
#     column_break = "dynamic_column_break"
#     html_fieldname = "dynamic_html"

#     custom_fields = {doctype_name: []}

#     # if not frappe.db.exists(
#     #     "Custom Field", {"dt": doctype_name, "fieldname": section_fieldname}
#     # ):
#     #     custom_fields[doctype_name].append(
#     #         dict(
#     #             fieldname=section_fieldname,
#     #             label="Dynamic Tab",
#     #             fieldtype="Tab Break",
#     #             insert_after=last_fieldname,
#     #             collapsible=1,  # <-- Acts as a tab
#     #         )
#     #     )

#     # ✅ 2. Add Column Break inside the section
#     # if not frappe.db.exists("Custom Field", {"dt": doctype_name, "fieldname": column_break}):
#     #     custom_fields[doctype_name].append(
#     #         dict(
#     #             fieldname=column_break,
#     #             label='Dynamic Column',
#     #             fieldtype='Column Break',
#     #             insert_after=section_fieldname,
#     #         )
#     #     )
#     if not frappe.db.exists(
#         "Custom Field", {"dt": doctype_name, "fieldname": html_fieldname}
#     ):
#         custom_fields[doctype_name].append(
#             dict(
#                 fieldname=html_fieldname,
#                 label="Dynamic HTML",
#                 fieldtype="HTML",
#                 insert_after=insert_after,
#                 options=f'<div><p style="color: blue;">Dynamic HTML Field Created in {doctype_name}</p></div>',
#             )
#         )

#     if custom_fields[doctype_name]:
#         create_custom_fields(custom_fields)
#         return f"Dynamic collapsible tab and HTML field created successfully in {doctype_name}."

#     return f"Dynamic collapsible tab and HTML field already exist in {doctype_name}."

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
def create_dynamic_client_script(doctype_name):
    """
    Creates a Client Script in the specified Doctype to populate dynamic_html field
    and triggers it on refresh.
    """
    script_name = f"{doctype_name}-CustomDocumentList"

    # Check if already exists
    if frappe.db.exists("Client Script", {"name": script_name}):
        return f"Client Script already exists for {doctype_name}"

    script_content = f"""
frappe.ui.form.on('{doctype_name}', {{
    refresh: function(frm) {{
        frm.trigger("dynamic_html");
    }},

    dynamic_html: function(frm) {{
        if (!frm.fields_dict.dynamic_html) {{
            console.log("dynamic_html field does not exist in this DocType. Skipping logic.");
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
                    console.log(r.message);
                    let html = `
                        <div style="margin-top: 10px;">
                            <h4>Document Records</h4>
                            <div style="display: flex; flex-wrap: wrap; gap: 10px;">`;

                    r.message.forEach(function(record) {{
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
                        if (record.attachments && record.attachments.length > 0) {{
                            html += `<div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px;">`;
                            record.attachments.forEach(function(file) {{
                                html += `
                                    <img src="${{file.file_url}}" alt="${{file.file_name || 'Attachment'}}"
                                        style="max-width:100%;max-height:100px;border-radius:4px;">
                                `;
                            }});
                            html += `</div>`;
                        }}

                        html += `
                            <h5 style="margin-top:0;margin-bottom:5px;">
                                <a href="/app/document-record/${{record.name}}" target="_blank">
                                    ${{record.documents_name || "Untitled"}}
                                </a>
                            </h5>`;

                        if (record.documet_number) {{
                            html += `
                                <p style="margin: 0;">
                                    <strong>Number:</strong> ${{record.documet_number}}
                                </p>
                            `;
                        }}

                        if (record.issue_date) {{
                            html += `
                                <p style="margin: 0;">
                                    <strong>Issue Date:</strong> ${{record.issue_date}}
                                </p>
                            `;
                        }}

                        if (record.expiry_date) {{
                            html += `
                                <p style="margin: 0;">
                                    <strong>Expiry Date:</strong> ${{record.expiry_date}}
                                </p>
                            `;
                        }}

                        
                        if (record.workflow_state) {{
                            html += `
                                <p style="margin: 0;">
                                    <strong>Status:</strong> ${{record.workflow_state}}
                                </p>
                            `;
                        }}

                        html += `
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
                                    onclick="frappe.set_route('Form', 'Document Record', '${{record.name}}')"
                                >
                                    Edit
                                </button>

                            </div>
                        `;
                    }});

                    html += `
                            </div>
                        </div>`;

                    frm.fields_dict.dynamic_html.$wrapper.html(html);
                }}
            }}
        }});
    }}
}});
"""


    # Create Client Script
    script_doc = frappe.new_doc("Client Script")
    script_doc.dt = doctype_name
    script_doc.script_type = "Client"
    script_doc.script = script_content
    script_doc.name = script_name
    script_doc.enabled = 1
    script_doc.insert(ignore_permissions=True)

    return f"Dynamic Client Script created for {doctype_name}"

def create_document_records_generic(doc, method):
    documents = get_documents(doc.doctype)
    if not documents:
        return

    for d in documents:
        document_name = d["name"]

        # Single query to check existing Document Record with same documents_name and link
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
            # Record already exists with same document_name and linked doc
            print(f"Document Record already exists: {existing_record[0].name}")
            continue

        # Else create new Document Record
        new_doc = frappe.new_doc("Document Record")
        new_doc.documents_name = document_name
        new_doc.workflow_state="Pending"
        new_doc.append("links", {"link_doctype": doc.doctype, "link_name": doc.name})
        new_doc.insert(ignore_permissions=True)
        print(f"Created Document Record: {new_doc.name}")
