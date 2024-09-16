import frappe
from frappe.utils import today
import ast

def execute(filters=None):
    print("\n\n\n\n", filters.get('status'))

    # Get today's date
    current_date = today()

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
        columns.extend(
            [
                {
                    "label": "Quantity Target",
                    "fieldname": "allocated_target",
                    "fieldtype": "Float",
                    "width": 200,
                },
                {
                    "label": "Quantity Target Achieved",
                    "fieldname": "target_achieved",
                    "fieldtype": "HTML",
                    "width": 200,
                    "class": "target-achieved",
                },
            ]
        )

    if report_type != "Sales Order" and report_type != "Lead":
        columns.extend(
            [
                {
                    "label": "Item Group",
                    "fieldname": "item_group",
                    "fieldtype": "Data",
                    "width": 150,
                },
                {
                    "label": "UOM",
                    "fieldname": "uom",
                    "fieldtype": "Data",
                    "width": 100,
                },
            ]
        )

    if report_type != "Sales Order":
        columns.extend(
            [
                {
                    "label": "Lead Target",
                    "fieldname": "allocated_lead_target",
                    "fieldtype": "Float",
                    "width": 200,
                },
                {
                    "label": "Lead Target Achieved",
                    "fieldname": "lead_target_achieved",
                    "fieldtype": "HTML",
                    "width": 200,
                },
            ]
        )

    # Initialize conditions for the SQL query
    conditions = []

    # Add conditions for sales_person and item_group filters
    if filters.get("sales_person"):
        conditions.append("sp.name = %(sales_person)s")

    if filters.get("item_group"):
        conditions.append("qt.item_group = %(item_group)s")

    # Combine all conditions for the WHERE clause
    where_clause = " AND ".join(conditions)
    if where_clause:
        where_clause = "WHERE " + where_clause

    # Build the SQL query based on the selected type
    query = f"""
                 SELECT 
                     sp.name AS sales_person_name,
                     qt.dates AS target_dates,
                     qt.daily_quantity AS allocated_target,
                     lt.dates AS lead_target_dates,
                     lt.daily_lead_target AS allocated_lead_target
         """

    if report_type != "Lead":
        query += f"""
                  , COALESCE(SUM(soi.conversion_factor), 0) AS target_achieved
              """

    if report_type != "Sales Order" and report_type != "Lead":
        query += f"""
                  , qt.item_group AS item_group,
                  qt.uom AS uom
              """

    if report_type != "Sales Order":
        query += f"""
                  , COALESCE(lead_counts.lead_target_achieved, 0) AS lead_target_achieved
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
                    sp.name, qt.item_group, qt.uom, qt.daily_quantity, lt.daily_lead_target, lead_counts.lead_target_achieved, qt.dates, lt.dates
            """

    # Execute the SQL query and fetch data
    data = frappe.db.sql(query, filters, as_dict=True)

    for row in data:
        # Convert target_dates and lead_target_dates strings to lists
        target_dates = ast.literal_eval(row.get("target_dates", "[]"))
        lead_target_dates = ast.literal_eval(row.get("lead_target_dates", "[]"))

        allocated_target = float(row.get("allocated_target", 0))
        target_achieved = float(row.get("target_achieved", 0))
        allocated_lead_target = float(row.get("allocated_lead_target", 0))
        lead_target_achieved = float(row.get("lead_target_achieved", 0))

        # Check if today's date is in the list of target dates
        if current_date in target_dates:
            # Apply conditional formatting for Quantity Target
            if allocated_target <= target_achieved:
                row["target_achieved"] = f'<p style="color: green;">{target_achieved}</p>'
            else:
                row["target_achieved"] = f'<p style="color: red;">{target_achieved}</p>'
        else:
            # If today's date is not in the target dates field, set the allocated_target and target_achieved to 0
            row["allocated_target"] = 0
            row["target_achieved"] = f'<p style="color: red;">0</p>'

        # Check if today's date is in the list of lead target dates
        if current_date in lead_target_dates:
            # Apply conditional formatting for Lead Target
            if allocated_lead_target <= lead_target_achieved:
                row["lead_target_achieved"] = f'<p style="color: green;">{lead_target_achieved}</p>'
            else:
                row["lead_target_achieved"] = f'<p style="color: red;">{lead_target_achieved}</p>'
        else:
            # If today's date is not in the lead target dates field, set the allocated_lead_target and lead_target_achieved to 0
            row["allocated_lead_target"] = 0
            row["lead_target_achieved"] = f'<p style="color: red;">0</p>'

    # Return columns and data
    return columns, data
