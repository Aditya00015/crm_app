import frappe

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)

    # ✅ Add total row
    if data:
        total_sample = sum(d.get("sample_qty_nos", 0) or 0 for d in data)
        distibute_sample = sum(d.get("distributed_qty", 0) or 0 for d in data)
        
        data.append({
            "name": "Total",
            "survey_user": "",
            "user_email": "",
            "employee_id": "",
            "employee_name": "",
            "first_name": "",
            "contact_no": "",
            "customer_group": "",
            "item_code": "",
            "stock_uom": "",
            "sample_qty_nos": total_sample,
            "distributed_qty": distibute_sample,
            "creation": ""
        })

    return columns, data


def get_columns():
    return [
        {"label": "Survey Form ID", "fieldname": "name", "fieldtype": "Link", "options": "Survey Form", "width": 180},
        {"label": "Survey User", "fieldname": "survey_user", "fieldtype": "Data", "width": 150},
        # {"label": "User Email", "fieldname": "user_email", "fieldtype": "Data", "width": 200},
        {"label": "Employee ID", "fieldname": "employee_id", "fieldtype": "Link", "options": "Employee", "width": 150},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 180},
        {"label": "First Name", "fieldname": "first_name", "fieldtype": "Data", "width": 150},
        {"label": "Contact No", "fieldname": "contact_no", "fieldtype": "Data", "width": 120},
        {"label": "Customer Group", "fieldname": "customer_group", "fieldtype": "Link", "options": "Customer Group", "width": 120},
        {"label": "Item Code", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 150},
        {"label": "Stock UOM", "fieldname": "stock_uom", "fieldtype": "Data", "width": 100},
        {"label": "Transferred Qty (Nos)", "fieldname": "sample_qty_nos", "fieldtype": "Float", "width": 150},
        {"label": "Distributed Qty", "fieldname": "distributed_qty", "fieldtype": "Float", "width": 150},
        {"label": "Creation Date", "fieldname": "creation", "fieldtype": "Datetime", "width": 180},
    ]


def get_data(filters):
    conditions = ["sf.docstatus = 1"]
    values = {}

    if filters.get("from_date") and filters.get("to_date"):
        conditions.append("DATE(sf.creation) BETWEEN %(from_date)s AND %(to_date)s")
        values["from_date"] = filters["from_date"]
        values["to_date"] = filters["to_date"]

    where_clause = " AND ".join(conditions)

    return frappe.db.sql(f"""
        SELECT
            sf.name,
            sf.user as survey_user,
            u.email as user_email,
            emp.name as employee_id,
            emp.employee_name,
            sf.first_name,
            sf.contact_no,
            sf.customer_group,
            sf.sample_qty as distributed_qty,

            -- ✅ Sum qty (Box)
            COALESCE(SUM(sei.qty), 0) as sample_qty,

            -- ✅ Convert to Nos using UOM Conversion
            COALESCE(SUM(sei.qty * ucd.conversion_factor), 0) as sample_qty_nos,

            sf.creation,
            sei.item_code,
            sei.uom as stock_uom
        FROM `tabSurvey Form` sf
        LEFT JOIN `tabUser` u ON u.name = sf.user
        LEFT JOIN `tabEmployee` emp ON emp.user_id = sf.user
        LEFT JOIN `tabWarehouse` w ON w.custom_user = sf.user
        LEFT JOIN `tabWarehouse Type` wt 
            ON wt.name = w.warehouse_type 
           AND wt.custom_is_sample_warehouse_ = 1
        LEFT JOIN `tabStock Entry Detail` sei ON sei.t_warehouse = w.name
        LEFT JOIN `tabStock Entry` se ON se.name = sei.parent 
            AND se.stock_entry_type = 'Material Transfer'
            AND se.docstatus = 1
        LEFT JOIN `tabUOM Conversion Detail` ucd 
            ON ucd.parent = sei.item_code 
            AND ucd.uom = 'Nos'
        WHERE {where_clause}
        GROUP BY sf.name, sei.item_code
        ORDER BY sf.creation DESC
    """, values, as_dict=True)
