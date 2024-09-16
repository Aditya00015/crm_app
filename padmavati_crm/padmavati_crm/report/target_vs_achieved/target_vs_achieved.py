import frappe

def execute(filters=None):
    print("\n\n\n\n", filters)

    # Determine the selected type from filters
    report_type = filters.get("type") if filters else ""

    # Define columns based on the selected type
    columns = [
        {
            "label": "Sales Person Name",
            "fieldname": "sales_person_name",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 150,
        },
    ]

    if report_type != "Lead":
        columns.extend([
            {
                "label": "Quantity Target",
                "fieldname": "allocated_target",
                "fieldtype": "Float",
                "width": 200,
            },
            {
                "label": "Quantity Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Float",
                "width": 200,
                "class": "target-achieved"  # Add a custom CSS class
            },
        ])

    if report_type != "Sales Order":
        columns.extend([
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Data",
                "width": 150,
            },
            {"label": "UOM", "fieldname": "uom", "fieldtype": "Data", "width": 100},
            {
                "label": "Lead Target",
                "fieldname": "allocated_lead_target",
                "fieldtype": "Float",
                "width": 200,
            },
            {
                "label": "Lead Target Achieved",
                "fieldname": "lead_target_achieved",
                "fieldtype": "Float",
                "width": 200,
            },
        ])

    # Initialize conditions for the SQL query
    conditions = []

    # Combine all conditions for the WHERE clause
    where_clause = " AND ".join(conditions)
    if where_clause:
        where_clause = "WHERE " + where_clause

    # Build the SQL query based on the selected type
    query = f"""
                 SELECT 
                     sp.name AS sales_person_name,
                     qt.item_group AS item_group,
                     qt.uom AS uom
         """

    if report_type != "Lead":
        query += f"""
                  , qt.daily_quantity AS allocated_target,
                  COALESCE(SUM(soi.conversion_factor), 0) AS target_achieved
              """

    if report_type != "Sales Order":
        query += f"""
                  , COALESCE(lt.daily_lead_target, 0) AS allocated_lead_target,
                  COALESCE(lead_counts.lead_target_achieved, 0) AS lead_target_achieved
              """

    query += f"""
                FROM 
                    `tabSales Person` AS sp
                JOIN 
                    `tabQuantity Target` AS qt
                ON 
                    sp.name = qt.parent
                LEFT JOIN 
                    `tabLead Target` AS lt
                ON 
                    sp.name = lt.parent
                LEFT JOIN 
                    (
                        SELECT 
                            st.sales_person AS sales_person,
                            COUNT(DISTINCT lead.name) AS lead_target_achieved
                        FROM 
                            `tabSales Order` AS so
                        JOIN 
                            `tabSales Team` AS st
                        ON 
                            so.name = st.parent
                        LEFT JOIN 
                            `tabLead` AS lead
                        ON 
                            st.sales_person = lead.custom_sales_person
                        WHERE 
                            so.docstatus = 1
                        GROUP BY 
                            st.sales_person
                    ) AS lead_counts
                ON 
                    sp.name = lead_counts.sales_person
                LEFT JOIN 
                    `tabSales Order` AS so
                ON 
                    EXISTS (
                        SELECT 1
                        FROM `tabSales Order Item` AS soi
                        JOIN `tabSales Team` AS st
                        ON so.name = st.parent
                        WHERE st.sales_person = sp.name
                          AND so.name = soi.parent
                          AND soi.item_group = qt.item_group
                          AND so.docstatus = 1
                  )
                LEFT JOIN 
                    `tabSales Order Item` AS soi
                ON 
                    so.name = soi.parent
                    AND soi.item_group = qt.item_group
                    AND so.docstatus = 1
                {where_clause}
                GROUP BY 
                    sp.name, qt.item_group, qt.uom, qt.daily_quantity, lt.daily_lead_target, lead_counts.lead_target_achieved
            """

    # Execute the SQL query and fetch data
    data = frappe.db.sql(query, filters, as_dict=True)

    # Return columns and data
    return columns, data
