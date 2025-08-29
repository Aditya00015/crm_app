import frappe

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)

    # ✅ Add total row
    if data:
        total_sample = sum(d.get("sample_qty", 0) or 0 for d in data)
        data.append({
            "name": "Total",
            "survey_user": "",
            "first_name": "",
            "contact_no": "",
            "customer_group": "",
            "sample_qty": total_sample,
            "creation": ""
        })

    return columns, data


def get_columns():
    return [
        {"label": "Survey Form ID", "fieldname": "name", "fieldtype": "Link", "options": "Survey Form", "width": 180},
        {"label": "Survey User", "fieldname": "survey_user", "fieldtype": "Data", "width": 180},
        {"label": "First Name", "fieldname": "first_name", "fieldtype": "Data", "width": 180},
        {"label": "Contact No", "fieldname": "contact_no", "fieldtype": "Data", "width": 150},
        {"label": "Customer Group", "fieldname": "customer_group", "fieldtype": "Link", "options": "Customer Group", "width": 150},
        {"label": "Sample Qty", "fieldname": "sample_qty", "fieldtype": "Int", "width": 120},
        {"label": "Creation Date", "fieldname": "creation", "fieldtype": "Datetime", "width": 180},
    ]


def get_data(filters):
    conditions = ["docstatus = 1"]
    values = {}

    if filters.get("from_date") and filters.get("to_date"):
        conditions.append("DATE(creation) BETWEEN %(from_date)s AND %(to_date)s")
        values["from_date"] = filters["from_date"]
        values["to_date"] = filters["to_date"]

    where_clause = " AND ".join(conditions)

    return frappe.db.sql(f"""
        SELECT
            name,
            user as survey_user,
            first_name,
            contact_no,
            customer_group,
            sample_qty,
            creation
        FROM `tabSurvey Form`
        WHERE {where_clause}
        ORDER BY creation DESC
    """, values, as_dict=True)
