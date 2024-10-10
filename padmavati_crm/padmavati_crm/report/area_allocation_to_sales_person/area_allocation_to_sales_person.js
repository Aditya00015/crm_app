frappe.query_reports["Area Allocation To Sales Person"] = {
    "filters": [
        {
            "fieldname": "doctype",
            "label": __("Doctype"),
            "fieldtype": "Select",
            "options": "\nCountry Zone\nStates\nState Zone\nDistricts\nDistrict Zone\nArea\nArea Zone\nSociety\nSub Society\nStreet\nAll Doctype",
            "default": "All Doctype",
            "reqd": 1
        },
        {
            "fieldname": "sales_person",
            "label": __("Sales Person"),
            "fieldtype": "Link",
            "options": "Sales Person",
            "default": "",
        },
        {
            "fieldname": "designation",
            "label": __("Designation"),
            "fieldtype": "Link",
            "options": "Designation",  // Assuming you have a doctype named Designation
            "default": "",
        },
        {
            "fieldname": "unique_code",
            "label": __("Unique Code"),
            "fieldtype": "Data",  // Use "Data" if it's a simple text code; use "Link" if it's linked to another doctype
            "default": "",
            "reqd": 0  // Set to 1 if it's a required field
        },
        {
            "fieldname": "include_inactive",
            "label": __("Area Allocated"),
            "fieldtype": "Check",  // This adds a checkbox field
            "default": 0  // Default unchecked (0), set to 1 if you want it checked by default
        }
    ]
};