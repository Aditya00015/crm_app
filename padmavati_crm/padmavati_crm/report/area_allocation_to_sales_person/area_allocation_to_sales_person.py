import frappe

def execute(filters=None):
    columns = [
        {"fieldname": "doctype", "label": "Doctype", "fieldtype": "Data", "width": 150},
        {"fieldname": "name", "label": "Name", "fieldtype": "Data", "width": 150},
        {"fieldname": "unique_code", "label": "Unique Code", "fieldtype": "Data", "width": 150},
        {"fieldname": "sales_person_name", "label": "Sales Person Name", "fieldtype": "Data", "width": 150},
        {"fieldname": "designation", "label": "Designation", "fieldtype": "Data", "width": 150},
        {"fieldname": "country", "label": "Country", "fieldtype": "Data", "width": 150}
    ]

    doctype_table_map = {
        "Country Zone": "tabCountry Zone",
        "States": "tabStates",
        "State Zone": "tabState Zone",
        "Districts": "tabDistricts",
        "District Zone": "tabDistrict Zone",
        "Area": "tabArea",
        "Area Zone": "tabArea Zone",
        "Society": "tabSociety",
        "Sub Society": "tabSub Society",
        "Street": "tabStreet"
    }

    selected_doctype = filters.get('doctype')
    selected_sales_person = filters.get('sales_person')
    selected_designation = filters.get('designation')
    selected_unique_code = filters.get('unique_code')
    include_inactive = filters.get('include_inactive')  # Check if the 'Include Inactive' checkbox is checked

    # Initialize query variables
    data = []
    params = []

    # Helper function to build the query
    def build_query(table_name, doctype_label):
        query = f"""
            SELECT 
                '{doctype_label}' as doctype, 
                cz.name, 
                cz.unique_code, 
                sp.sales_person_name, 
                e.designation,
                cz.country
            FROM 
                `{table_name}` cz
            LEFT JOIN 
                `tabSales Person` sp ON cz.sales_person = sp.name
            LEFT JOIN 
                `tabEmployee` e ON sp.employee = e.name
            WHERE 
                1 = 1
        """
        # If 'include_inactive' is not checked, include only records where sales_person is not null (active)
        if include_inactive:
            query += " AND cz.sales_person IS NOT NULL"
        return query

    # Process single selected doctype
    if selected_doctype in doctype_table_map:
        table_name = doctype_table_map[selected_doctype]
        query = build_query(table_name, selected_doctype)

        # Add filters if provided
        if selected_sales_person:
            query += " AND sp.name = %s"
            params.append(selected_sales_person)
        if selected_designation:
            query += " AND e.designation = %s"
            params.append(selected_designation)
        if selected_unique_code:
            query += " AND cz.unique_code LIKE %s"
            params.append(f'%{selected_unique_code}%')

        # Execute the query
        data = frappe.db.sql(query, params)

    # Process all doctypes
    elif selected_doctype == "All Doctype":
        union_queries = []
        for doctype, table in doctype_table_map.items():
            sub_query = build_query(table, doctype)

            # Add filters if provided
            if selected_sales_person:
                sub_query += " AND sp.name = %s"
                params.append(selected_sales_person)
            if selected_designation:
                sub_query += " AND e.designation = %s"
                params.append(selected_designation)
            if selected_unique_code:
                sub_query += " AND cz.unique_code LIKE %s"
                params.append(f'%{selected_unique_code}%')

            union_queries.append(sub_query)

        if union_queries:
            union_query = " UNION ALL ".join(union_queries)
            data = frappe.db.sql(union_query, params)

    return columns, data