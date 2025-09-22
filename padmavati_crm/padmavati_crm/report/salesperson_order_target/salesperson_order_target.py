from frappe.utils import getdate, today, flt
import frappe
from datetime import timedelta, datetime
import calendar


def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data


def get_columns(filters):
    columns = [
        {
            "label": "Employee ID",
            "fieldname": "employee_id",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Employee Name",
            "fieldname": "employee_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Employee Designation",
            "fieldname": "designation",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Item Group",
            "fieldname": "item_group",
            "fieldtype": "Data",
            "width": 150,
        },
    ]

    view_type = filters.get("view_type")

    if view_type == "Yearly":
        columns.append(
            {
                "label": f"{filters.get('year')} Total",
                "fieldname": "year_total",
                "fieldtype": "Data",
                "width": 120,
            }
        )
    elif view_type == "Quarterly":
        for q in range(1, 5):
            columns.append({
                "label": f"Q{q}",
                "fieldname": f"quarter_{q}",
                "fieldtype": "Data",
                "width": 120
            })
    elif view_type == "Weekly":
        for i in range(1, 6):
            columns.append(
                {
                    "label": f"Week {i}",
                    "fieldname": f"week_{i}",
                    "fieldtype": "Data",
                    "width": 100,
                }
            )
    elif view_type == "Monthly":
        for month in range(1, 13):
            month_name = calendar.month_name[month]
            columns.append(
                {
                    "label": month_name,
                    "fieldname": f"month_{month:02d}",
                    "fieldtype": "Data",
                    "width": 100,
                }
            )
    elif view_type == "Daily":
        month_number = datetime.strptime(filters.get("month"), "%B").month
        year_doc = frappe.get_doc("Fiscal Year", filters.get("year"))
        year = year_doc.year_start_date.year
        last_day = calendar.monthrange(year, month_number)[1]
        for day in range(1, last_day + 1):
            date_key = f"{year}-{month_number:02d}-{day:02d}"  # internal key
            date_label = f"{day:02d}/{month_number:02d}/{year}"  # user-friendly
            columns.append(
                {
                    "label": date_label,
                    "fieldname": date_key,
                    "fieldtype": "Data",
                    "width": 120,
                }
            )

    return columns


def daterange(start_date, end_date):
    for n in range((end_date - start_date).days + 1):
        yield start_date + timedelta(n)


def get_data(filters):
    view_type = filters.get("view_type")
    fiscal_year_name = filters.get("year")

    if not fiscal_year_name:
        frappe.throw("Please select a Fiscal Year.")

    fiscal_year = frappe.get_doc("Fiscal Year", fiscal_year_name)
    fiscal_start = fiscal_year.year_start_date
    fiscal_end = fiscal_year.year_end_date

    if view_type == "Yearly":
        from_date = fiscal_start
        to_date = fiscal_end

    elif view_type == "Quarterly":
        from_date = fiscal_start
        to_date = fiscal_end
       
    elif view_type in ("Weekly", "Daily"):
        month = filters.get("month")
        month_number = datetime.strptime(month, "%B").month

        fiscal_months = [
            (fiscal_start + timedelta(days=i)).month
            for i in range((fiscal_end - fiscal_start).days + 1)
        ]

        if month_number not in fiscal_months:
            frappe.throw(
                f"The selected month '{month}' is not within Fiscal Year {fiscal_year_name}."
            )

        matching_dates = [
            (fiscal_start + timedelta(days=i))
            for i in range((fiscal_end - fiscal_start).days + 1)
            if (fiscal_start + timedelta(days=i)).month == month_number
        ]
        year = matching_dates[0].year

        from_date = datetime(year, month_number, 1).date()
        last_day = calendar.monthrange(year, month_number)[1]
        to_date = datetime(year, month_number, last_day).date()

    elif view_type == "Monthly":
        from_date = fiscal_start
        to_date = fiscal_end

    else:
        frappe.throw("Invalid View Type")

    # ---- Map employees to sales persons ----
    sales_person_map = {}
    employee_filters = {}
    
    if filters.get("employee"):
        employee_filters["name"] = filters.get("employee")
    if filters.get("status"):
        employee_filters["status"] = filters.get("status")

    employees = frappe.get_all(
        "Employee",
        filters=employee_filters,
        fields=["name", "employee_name", "user_id", "designation"],
    )

    for emp in employees:
        sp = frappe.db.get_value("Sales Person", {"employee": emp.name}, ["name"], as_dict=True)
        if not sp:
            continue
        if not emp.user_id:
            continue

        email = frappe.db.get_value("User", emp.user_id, "email", cache=True)
        if not email:
            continue

        sales_person_map[email] = {
            "sales_person": sp.name,
            "employee_id": emp.name,
            "employee_name": emp.employee_name,
            "designation": emp.designation,
        }

    # ---- Collect data ----
    report_data = {}

    for single_date in daterange(from_date, to_date):
        day = single_date.day
        week = (day - 1) // 7 + 1
        week_key = f"week_{week}"
        day_key = single_date.strftime("%Y-%m-%d")
        month_key = f"month_{single_date.month:02d}"
        start_time = f"{single_date} 00:00:00"
        end_time = f"{single_date} 23:59:59"
        quarter = ((single_date.month - 1) // 3) + 1
        quarter_key = f"quarter_{quarter}"

        # ---- Sales Order Items grouped by Sales Person + Item Group ----
        sales_order_items = frappe.db.sql("""
            SELECT so.custom_sales_person as sales_person,
                   soi.item_group,
                   SUM(soi.qty) as qty,
                   SUM(soi.amount) as amount
            FROM `tabSales Order Item` soi
            JOIN `tabSales Order` so ON so.name = soi.parent
            WHERE so.creation BETWEEN %(start_time)s AND %(end_time)s
            GROUP BY so.custom_sales_person, soi.item_group
        """, {"start_time": start_time, "end_time": end_time}, as_dict=True)

        # ---- Targets (Daily Item Group Target) grouped by Sales Person + Item Group ----
        targets = frappe.db.sql("""
            SELECT 
                ta.sales_person_id,
                digt.items as item_group,
                digt.target as target_qty,         
                digt.target_amount as target_amount
            FROM `tabTarget Assignment` ta
            LEFT JOIN `tabDaily Item Group Target` digt
                ON digt.parent = ta.name
                AND digt.parenttype = 'Target Assignment'
            WHERE ta.fromdate <= %(end_time)s
            AND ta.to_date >= %(start_time)s
        """, {"start_time": start_time, "end_time": end_time}, as_dict=True)

        # Initialize report_data for each sales person + item group
        for user_email, details in sales_person_map.items():
            sp = details["sales_person"]
            if sp not in report_data:
                report_data[sp] = {
                    "employee_id": details["employee_id"],
                    "employee_name": details["employee_name"],
                    "designation": details["designation"],
                    "Revisit": {},      # {item_group: {period_key: qty}}
                    "Target": {},       # {item_group: {period_key: qty_target}}
                }

        # Populate actual sales (qty) by item group
        for so_row in sales_order_items:
            sp = so_row.sales_person
            if not sp:
                continue
            ig = so_row.item_group or "Others"
            qty = so_row.qty or 0

            if ig not in report_data[sp]["Revisit"]:
                report_data[sp]["Revisit"][ig] = {}

            key = (view_type == "Yearly" and "year_total") or \
                  (view_type == "Weekly" and week_key) or \
                  (view_type == "Monthly" and month_key) or \
                  (view_type == "Daily" and day_key) or \
                  (view_type == "Quarterly" and quarter_key)

            report_data[sp]["Revisit"][ig][key] = \
                report_data[sp]["Revisit"][ig].get(key, 0) + qty

        # Populate targets (qty) by item group
        for t in targets:
            sp = t.sales_person_id
            if not sp:
                continue
            ig = t.item_group or "Others"
            qty_target = flt(t.target_qty)

            if ig not in report_data[sp]["Target"]:
                report_data[sp]["Target"][ig] = {}

            key = (view_type == "Yearly" and "year_total") or \
                  (view_type == "Weekly" and week_key) or \
                  (view_type == "Monthly" and month_key) or \
                  (view_type == "Daily" and day_key) or \
                  (view_type == "Quarterly" and quarter_key)

            report_data[sp]["Target"][ig][key] = \
                report_data[sp]["Target"][ig].get(key, 0) + qty_target

    # ---- Build Final Data ----
    final_data = []
    for sp, metrics in report_data.items():
        for ig, revisits_by_period in metrics["Revisit"].items():
            row = {
                "employee_id": metrics["employee_id"],
                "employee_name": metrics["employee_name"],
                "designation": metrics["designation"],
                "sales_person": sp,
                "item_group": ig,
                "metric": "Qty",
            }

            if view_type == "Yearly":
                actual = revisits_by_period.get("year_total", 0)
                target = metrics["Target"].get(ig, {}).get("year_total", 0)
                row["year_total"] = f"{actual}/{target}" if target else actual
            elif view_type == "Quarterly":
                for q in range(1, 5):
                    key = f"quarter_{q}"
                    actual = revisits_by_period.get(key, 0)
                    target = metrics["Target"].get(ig, {}).get(key, 0)
                    row[key] = f"{actual}/{target}" if target else actual
            elif view_type == "Weekly":
                for i in range(1, 6):
                    key = f"week_{i}"
                    actual = revisits_by_period.get(key, 0)
                    target = metrics["Target"].get(ig, {}).get(key, 0)
                    row[key] = f"{actual}/{target}" if target else actual
            elif view_type == "Monthly":
                for month in range(1, 13):
                    key = f"month_{month:02d}"
                    actual = revisits_by_period.get(key, 0)
                    target = metrics["Target"].get(ig, {}).get(key, 0)
                    row[key] = f"{actual}/{target}" if target else actual
            elif view_type == "Daily":
                holiday = get_employee_holidays(metrics["employee_id"], filters)
                holidays_map = {h['holiday_date']: h['status'] for h in holiday}
                month_number = datetime.strptime(filters.get("month"), "%B").month
                year_doc = frappe.get_doc("Fiscal Year", filters.get("year"))
                year = year_doc.year_start_date.year
                last_day = calendar.monthrange(year, month_number)[1]
                for day in range(1, last_day + 1):
                    date_key = f"{year}-{month_number:02d}-{day:02d}"
                    if getdate(date_key) in holidays_map:
                        row[date_key] = holidays_map[getdate(date_key)]
                    else:
                        actual = revisits_by_period.get(date_key, 0)
                        target = metrics["Target"].get(ig, {}).get(date_key, 0)
                        row[date_key] = f"{actual}/{target}" if target else actual

            final_data.append(row)

    return final_data


def get_employee_holidays(employee_id, filters, from_date=None, to_date=None):
    holiday_list = frappe.db.get_value("Employee", employee_id, "holiday_list")
    if not holiday_list:
        return []

    week_of = frappe.db.get_value("Holiday List", holiday_list, "weekly_off")

    fiscal_year = frappe.get_doc("Fiscal Year", filters["year"])
    year = fiscal_year.year_start_date.year
    month_number = datetime.strptime(filters["month"], "%B").month

    holidays = frappe.db.sql(
        """
        SELECT holiday_date, description
        FROM `tabHoliday`
        WHERE parent = %(holiday_list)s 
          AND MONTH(holiday_date) = %(month)s 
          AND YEAR(holiday_date) = %(year)s
        """,
        {"holiday_list": holiday_list, "month": month_number, "year": year},
        as_dict=1,
    )

    holiday_results = []
    for holiday in holidays:
        h_date = getdate(holiday["holiday_date"])
        if week_of and h_date.strftime("%A") == week_of:
            holiday_status = "WO"
        else:
            holiday_status = "HO"
        holiday_results.append({"holiday_date": h_date, "status": holiday_status})

    return holiday_results
