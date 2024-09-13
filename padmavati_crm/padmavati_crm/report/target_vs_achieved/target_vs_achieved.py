import frappe

def execute(filters=None):
    # Define the columns to display in the report
    columns = [
        {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
        {"label": "Item Group", "fieldname": "item_group", "fieldtype": "Data", "width": 150},
        {"label": "UOM", "fieldname": "uom", "fieldtype": "Data", "width": 100},
        {"label": "Daily Qty", "fieldname": "daily_qty", "fieldtype": "Float", "width": 100},
        {"label": "Weekly Qty", "fieldname": "weekly_qty", "fieldtype": "Float", "width": 100},
        {"label": "Daily Achieved Qty", "fieldname": "daily_achieved_qty", "fieldtype": "Float", "width": 150},
        {"label": "Weekly Achieved Qty", "fieldname": "weekly_achieved_qty", "fieldtype": "Float", "width": 150},
        {"label": "Employee", "fieldname": "employee", "fieldtype": "Data", "width": 150},
        {"label": "Company", "fieldname": "company", "fieldtype": "Data", "width": 150},
    ]

    # Initialize conditions for the SQL query
    conditions = []
    
    # Filter conditions based on the filters provided
    if filters.get("company"):
        conditions.append("`emp`.`company` = %(company)s")
    if filters.get("sales_person"):
        conditions.append("`sp`.`name` = %(sales_person)s")
    if filters.get("item_group"):
        conditions.append("`qt`.`item_group` = %(item_group)s")
    if filters.get("min_daily_qty"):
        conditions.append("`qt`.`daily_quantity` >= %(min_daily_qty)s")
    if filters.get("max_daily_qty"):
        conditions.append("`qt`.`daily_quantity` <= %(max_daily_qty)s")
    if filters.get("min_weekly_qty"):
        conditions.append("`qt`.`weekly_quantity_target` >= %(min_weekly_qty)s")
    if filters.get("max_weekly_qty"):
        conditions.append("`qt`.`weekly_quantity_target` <= %(max_weekly_qty)s")

    # Combine all conditions for the WHERE clause
    where_clause = " AND ".join(conditions)
    if where_clause:
        where_clause = "WHERE " + where_clause

    # Execute the SQL query and fetch data
    data = frappe.db.sql(f"""
        SELECT 
            `sp`.`name` AS `sales_person_name`,
            `qt`.`item_group` AS `item_group`,
            `qt`.`uom` AS `uom`,
            `qt`.`daily_quantity` AS `daily_qty`,
            `qt`.`weekly_quantity_target` AS `weekly_qty`,
            `qt`.`daily_quantity_acheived` AS `daily_achieved_qty`,
            `qt`.`weekly_quantity_acheived` AS `weekly_achieved_qty`,
            `sp`.`employee` AS `employee`,
            `emp`.`company` AS `company`
        FROM 
            `tabSales Person` AS `sp`
        JOIN 
            `tabQuantity Target` AS `qt` 
        ON 
            `sp`.`name` = `qt`.`parent`
        LEFT JOIN 
            `tabEmployee` AS `emp`
        ON 
            `sp`.`employee` = `emp`.`name`
        {where_clause}
    """, filters, as_dict=True)

    # Return columns and data
    return columns, data



# import frappe

# def execute(filters=None):
#     # Define the columns to display in the report
#     columns = [
#         {"label": "Sales Person Name", "fieldname": "sales_person_name", "fieldtype": "Data", "width": 150},
#         {"label": "Item Group", "fieldname": "item_group", "fieldtype": "Data", "width": 150},
#         {"label": "UOM", "fieldname": "uom", "fieldtype": "Data", "width": 100},
#         {"label": "Daily Qty", "fieldname": "daily_qty", "fieldtype": "Float", "width": 100},
#         {"label": "Weekly Qty", "fieldname": "weekly_qty", "fieldtype": "Float", "width": 100},
#         {"label": "Daily Achieved Qty", "fieldname": "daily_achieved_qty", "fieldtype": "Float", "width": 150},
#         {"label": "Weekly Achieved Qty", "fieldname": "weekly_achieved_qty", "fieldtype": "Float", "width": 150},
#         {"label": "Employee", "fieldname": "employee", "fieldtype": "Data", "width": 150},
#         {"label": "Company", "fieldname": "company", "fieldtype": "Data", "width": 150},
#     ]

#     # Initialize conditions for the SQL query
#     conditions = []
    
#     # Add filters based on user input
#     if filters.get("company"):
#         conditions.append("`emp`.`company` = %(company)s")
#     if filters.get("sales_person"):
#         conditions.append("`sp`.`name` = %(sales_person)s")
#     if filters.get("item_group"):
#         conditions.append("`qt`.`item_group` = %(item_group)s")
    
#     # Add conditions for daily and weekly quantities
#     if filters.get("min_daily_qty"):
#         conditions.append("`qt`.`daily_quantity` >= %(min_daily_qty)s")
#     if filters.get("max_daily_qty"):
#         conditions.append("`qt`.`daily_quantity` <= %(max_daily_qty)s")
#     if filters.get("min_weekly_qty"):
#         conditions.append("`qt`.`weekly_quantity_target` >= %(min_weekly_qty)s")
#     if filters.get("max_weekly_qty"):
#         conditions.append("`qt`.`weekly_quantity_target` <= %(max_weekly_qty)s")

#     # Combine all conditions for the WHERE clause
#     where_clause = " AND ".join(conditions)
#     if where_clause:
#         where_clause = "WHERE " + where_clause

#     # Execute the SQL query and fetch data
#     data = frappe.db.sql(f"""
#         SELECT 
#             `sp`.`name` AS `sales_person_name`,
#             `qt`.`item_group` AS `item_group`,
#             `qt`.`uom` AS `uom`,
#             `qt`.`daily_quantity` AS `daily_qty`,
#             `qt`.`weekly_quantity_target` AS `weekly_qty`,
#             `qt`.`daily_quantity_acheived` AS `daily_achieved_qty`,
#             `qt`.`weekly_quantity_acheived` AS `weekly_achieved_qty`,
#             `sp`.`employee` AS `employee`,
#             `emp`.`company` AS `company`
#         FROM 
#             `tabSales Person` AS `sp`
#         JOIN 
#             `tabQuantity Target` AS `qt` 
#         ON 
#             `sp`.`name` = `qt`.`parent`
#         LEFT JOIN 
#             `tabEmployee` AS `emp`
#         ON 
#             `sp`.`employee` = `emp`.`name`
#         {where_clause}
#     """, filters, as_dict=True)

#     # Return columns and data
#     return columns, data
