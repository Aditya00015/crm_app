import frappe
from frappe import enqueue


def SalesPerson_enqueue(doc, event):

    emp_doc = frappe.get_doc("Employee", doc.employee)
    enqueue(
        "padmavati_crm.public.py.salesPerson.sales_person_target_templete",
        queue="long",
        employee_name=doc.employee,
        template=emp_doc.get("custom_target_template")
    )

def sales_person_target_templete(employee_name, template):
    target_templates = frappe.get_doc("Sales Person Target Template", template)

    if not target_templates:
        frappe.log_error("No matching templates found", "Sales Person Target Template")
        return

    lead_allocation = target_templates.get("lead_allocation")
    item_group_distribution = target_templates.get("item_group_distribution")
    item_distribution = target_templates.get("item_distribution")
    from_date = target_templates.get("from_date")
    to_date = target_templates.get("to_date")
    include_sundays = target_templates.get("include_sundays")
    consider_holiday_list = target_templates.get("consider_holiday_list")
    target = target_templates.get("target")

    enqueue(
        "padmavati_crm.public.py.salesPerson.add_value_to_sales_person",
        queue="long",
        employee_name=employee_name,
        template_name=target_templates.name,
        template_data=target_templates.as_dict(),
        lead_allocation=lead_allocation,
        item_group_distribution=item_group_distribution,
        item_distribution=item_distribution,
        from_date=from_date,
        to_date=to_date,
        target_=target,
        include_sundays=include_sundays,
        consider_holiday_list=consider_holiday_list,
    
    )

def add_value_to_sales_person(employee_name, template_name, template_data, lead_allocation, item_group_distribution, item_distribution, from_date, to_date, target_,include_sundays,consider_holiday_list):
    sales_person = frappe.get_list("Sales Person", filters={"employee" : employee_name}, fields=["name"])
    if sales_person:
        sales_person_doc = frappe.get_doc("Sales Person", sales_person[0]["name"])
        for lead in lead_allocation:
            sales_person_doc.append("custom_lead", {
                "date": from_date,
                "to": to_date,
                "consider_holiday_list":consider_holiday_list,
                "including_sundays":include_sundays,
                "target": lead.get("per_day_target")
            })
        sales_person_doc.save()
        frappe.db.commit()

    # # Uncomment and modify as needed
    # # for item_group in item_group_distribution:
    # #     sales_person.append("custom_daily_item_group_details", {
    # #         "item_group": item_group.get("item_group"),
    # #         "distribution": item_group.get("distribution")
    # #     })

    # # for item in item_distribution:
    # #     sales_person.append("item_distribution", {
    # #         "item_code": item.get("item_code"),
    # #         "distribution": item.get("distribution")
    # #     })

