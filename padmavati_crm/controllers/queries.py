import frappe

@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def lead_query(doctype, txt, searchfield, start, page_len, filters):
    filters = frappe._dict(filters)

    return frappe.db.sql(
        """
        SELECT cg.name
        FROM `tabCustomer Group` cg
        WHERE cg.custom_is_lead_group = 1
        AND EXISTS (
            SELECT 1 FROM `tabTemplate Assignees` ta
            WHERE ta.parent = cg.name
            AND ta.designation = %(salesPersonDesignation)s
        )
        AND cg.name LIKE %(txt)s
        ORDER BY 
        IF(LOCATE(%(_txt)s, cg.name), LOCATE(%(_txt)s, cg.name), 99999),
        cg.name
        LIMIT %(start)s, %(page_len)s
        """,
        {
            "salesPersonDesignation": filters.get("salesPersonDesignation"),
            "txt": "%{}%".format(txt),
            "_txt": txt.replace("%", ""),
            "start": start,
            "page_len": page_len,
        },
    )


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def customGroup_query(doctype, txt, searchfield, start, page_len, filters):
    filters = frappe._dict(filters)
    targetSettingsDoc = frappe.get_doc("Target Settings")
    targetSettingsDesignations = [
        data.get("designation") for data in targetSettingsDoc.get("designations") if data.get("designation")
    ]

    if not targetSettingsDesignations:
        return []  
    return frappe.db.sql(
        """
        SELECT desgn.name
        FROM `tabDesignation` desgn
        WHERE desgn.custom_is_salesperson = %(custom_is_salesperson)s
        AND desgn.name IN %(targetSettingsDesignations)s
        """,
        {
            "custom_is_salesperson": filters.get("custom_is_salesperson"),
            "targetSettingsDesignations": tuple(targetSettingsDesignations), 
            "txt": "%{}%".format(txt),
            "_txt": txt.replace("%", ""),
            "start": start,
            "page_len": page_len,
        }
    )
