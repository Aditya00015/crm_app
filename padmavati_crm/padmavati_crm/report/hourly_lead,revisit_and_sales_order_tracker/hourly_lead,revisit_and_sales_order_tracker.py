import frappe
from frappe.utils import today
from frappe.utils import getdate, add_days
from datetime import timedelta

from frappe.utils import get_datetime, add_to_date

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)  
    return columns, data



def get_columns():
    columns = [
        {
            "label": "Sales Person",
            "fieldname": "sales_person",
            "fieldtype": "Data",
            "width": 150,
        }
    ]
    columns.append(
        {"label": "Metric", "fieldname": "metric", "fieldtype": "Data", "width": 120}
    )

    for hour in range(0, 24):
        hour_str = f"{str(hour).zfill(2)}:00"
        columns.append(
            {"label": hour_str, "fieldname": hour_str, "fieldtype": "Int", "width": 80}
        )

    return columns

def daterange(start_date, end_date):
    for n in range(int((end_date - start_date).days) + 1):
        yield start_date + timedelta(n)

def get_data(filters):
    report_data = {}
    from_date = getdate(filters.get("from_date")) if filters.get("from_date") else getdate(today())
    # to_date = getdate(filters.get("to_date")) if filters.get("to_date") else getdate(today())

    sales_person_map = {} 
    sales_persons = frappe.get_all("Sales Person", fields=["name", "employee"])

    for sp in sales_persons:
        # Apply sales_person filter
        if filters.get("sales_person") and filters.get("sales_person") != sp.name:
            continue

        user_id = frappe.db.get_value("Employee", sp.employee, "user_id")

        if user_id:
            user_email = frappe.db.get_value("User", user_id, "email", cache=True)
            if user_email:
                sales_person_map[user_email] = sp.name

    for hour in range(0, 24):
        hour_key = f"{str(hour).zfill(2)}:00"

        for single_date in daterange(from_date, from_date):
            for hour in range(0, 24):
                start_time = get_datetime(f"{single_date} {str(hour).zfill(2)}:00:00")
                end_time = add_to_date(start_time, hours=1, seconds=-1)

                leads = frappe.get_all(
                    "Lead",
                    filters={"creation": ["between", [start_time, end_time]]},
                    fields=["custom_sales_person"],
                )
                delivery_note = frappe.get_all(
                    "Delivery Note",
                    filters={"creation": ["between", [start_time, end_time]], "docstatus": 1},
                    fields=["name"],
                )
                revisits = frappe.get_all(
                    "Event",
                    filters={"starts_on": ["between", [start_time, end_time]]},
                    fields=["custom_sales_person"],
                )
                sales_orders = frappe.get_all(
                    "Sales Order",
                    filters={"creation": ["between", [start_time, end_time]], "docstatus": 1},
                    fields=["name"],
                )

            for user_email, sales_person in sales_person_map.items():
                if sales_person not in report_data:
                    report_data[sales_person] = {
                        "Lead": {},
                        "Revisit": {},
                        "Sales Order": {},
                        "Delivery Note": {},
                    }

                report_data[sales_person]["Lead"][hour_key] = report_data[sales_person][
                    "Lead"
                ].get(hour_key, 0) + len([l for l in leads if l.custom_sales_person == sales_person])
                report_data[sales_person]["Revisit"][hour_key] = report_data[sales_person][
                    "Revisit"
                ].get(hour_key, 0) + len([r for r in revisits if r.custom_sales_person == sales_person])
                # report_data[sales_person]["Sales Order"][hour_key] = report_data[
                #     sales_person
                # ]["Sales Order"].get(hour_key, 0) + len(
                #     [s for s in sales_orders if s.custom_sales_person == sales_person]
                # )
                count = 0
                for so in sales_orders:
                    sales_team = frappe.get_all(
                        "Sales Team",
                        filters={"parent": so.name, "sales_person": sales_person},
                        fields=["sales_person"]
                    )
                    if sales_team:
                        count += 1

                report_data[sales_person]["Sales Order"][hour_key] = report_data[sales_person]["Sales Order"].get(hour_key, 0) + count

                # report_data[sales_person]["Delivery Note"][hour_key] = report_data[
                #     sales_person
                # ]["Delivery Note"].get(hour_key, 0) + len(
                #     [d for d in delivery_note if d.custom_sales_person == sales_person]
                # )
                count = 0
                for so in delivery_note:
                    sales_team = frappe.get_all(
                        "Sales Team",
                        filters={"parent": so.name, "sales_person": sales_person},
                        fields=["sales_person"]
                    )
                    if sales_team:
                        count += 1

                report_data[sales_person]["Delivery Note"][hour_key] = report_data[sales_person]["Delivery Note"].get(hour_key, 0) + count

    final_data = []
    for owner, metrics in report_data.items():
        first_row = True
        for metric_name in ["Lead", "Revisit", "Sales Order","Delivery Note"]:
            row = {"sales_person": owner if first_row else "", "metric": metric_name}
            for hour in range(0, 24):
                hour_key = f"{str(hour).zfill(2)}:00"
                row[hour_key] = metrics[metric_name].get(hour_key, 0)
            final_data.append(row)
            first_row = False

    return final_data
