import frappe
from frappe import enqueue

def SalesPerson_enqueue(doc, event):
    enqueue(
        "padmavati_crm.public.py.salesPerson.employee_details",
        queue="long",
        employee_name=doc.employee,
    )

def employee_details(employee_name):
    employee_record = frappe.get_doc("Employee", employee_name)
    sales_person = frappe.get_list("Sales Person", filters={"employee" : employee_name}, fields=["name"])
    sales_person_doc = frappe.get_doc("Sales Person", sales_person[0].get("name"))
    if employee_record.get("custom_target_allocation"):
        for data in employee_record.get("custom_target_allocation"):
            if data.get("per_day_lead_target"):
                sales_person_doc.append("custom_lead", {
                    "date" : data.get("from_date"),
                    "to" : data.get("to_date"),
                    "target" : data.get("per_day_lead_target"),
                    "target_type" : "CTC Based",
                    "including_sundays" : employee_record.get("custom_include_sundays"),
                    "consider_holiday_list" : employee_record.get("custom_consider_holidays"),
                    "holiday_list" : employee_record.get("holiday_list")
                })
            if data.get("per_day_re_visit_target"):
                sales_person_doc.append("custom_daily_visit_details", {
                    "from" : data.get("from_date"),
                    "to" : data.get("to_date"),
                    "target" : data.get("per_day_re_visit_target"),
                    "target_type" : "CTC Based",
                    "including_sundays" : employee_record.get("custom_include_sundays"),
                    "consider_holiday_list" : employee_record.get("custom_consider_holidays"),
                    "holiday_list" : employee_record.get("holiday_list")
                })
            if data.get("per_day_order_target"):
                sales_person_doc.append("custom_daily_item_group_details", {
                    "item_group" : employee_record.get("custom_item_group_to_be_allocated"),
                    "uom" : "Box",
                    "date" : data.get("from_date"),
                    "to_date" : data.get("to_date"),
                    "included_sundays" : employee_record.get("custom_include_sundays"),
                    "consider_holiday_list" : employee_record.get("custom_consider_holidays"),
                    "holiday_list" : employee_record.get("holiday_list"),
                    "target" : data.get("per_day_order_target"),
                    "target_type" : "CTC Based",
                })
    sales_person_doc.save()
    frappe.db.commit()
