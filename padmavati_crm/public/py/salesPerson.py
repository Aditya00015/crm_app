import frappe
import calendar
from frappe import enqueue
from frappe.utils import today
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta


def SalesPerson_enqueue(doc, event):
    enqueue(
        "padmavati_crm.public.py.salesPerson.employee_details",
        queue="long",
        employee_name=doc.employee,
    )


def employee_details(employee_name):
    employee_record = frappe.get_doc("Employee", employee_name)
    if employee_record.get("custom_target_allocation"):
        sales_person = frappe.get_list(
            "Sales Person", filters={"employee": employee_name}, fields=["name"]
        )
        sales_person_doc = frappe.get_doc("Sales Person", sales_person[0].get("name"))
        if employee_record.get("custom_target_allocation"):
            for data in employee_record.get("custom_target_allocation"):
                if data.get("per_day_lead_target"):
                    sales_person_doc.append(
                        "custom_lead",
                        {
                            "date": data.get("from_date"),
                            "to": data.get("to_date"),
                            "target": data.get("per_day_lead_target"),
                            "target_type": "CTC Based",
                            "including_sundays": employee_record.get(
                                "custom_include_sundays"
                            ),
                            "consider_holiday_list": employee_record.get(
                                "custom_consider_holidays"
                            ),
                            "holiday_list": employee_record.get("holiday_list"),
                        },
                    )
                if data.get("per_day_re_visit_target"):
                    sales_person_doc.append(
                        "custom_daily_visit_details",
                        {
                            "from": data.get("from_date"),
                            "to": data.get("to_date"),
                            "target": data.get("per_day_re_visit_target"),
                            "target_type": "CTC Based",
                            "including_sundays": employee_record.get(
                                "custom_include_sundays"
                            ),
                            "consider_holiday_list": employee_record.get(
                                "custom_consider_holidays"
                            ),
                            "holiday_list": employee_record.get("holiday_list"),
                        },
                    )
                if data.get("per_day_order_target"):
                    sales_person_doc.append(
                        "custom_daily_item_group_details",
                        {
                            "item_group": employee_record.get(
                                "custom_item_group_to_be_allocated"
                            ),
                            "uom": "Box",
                            "date": data.get("from_date"),
                            "to_date": data.get("to_date"),
                            "included_sundays": employee_record.get(
                                "custom_include_sundays"
                            ),
                            "consider_holiday_list": employee_record.get(
                                "custom_consider_holidays"
                            ),
                            "holiday_list": employee_record.get("holiday_list"),
                            "target": data.get("per_day_order_target"),
                            "target_type": "CTC Based",
                        },
                    )
        sales_person_doc.save()
        frappe.db.commit()
    elif employee_record.get("custom_target_template"):
        finalItemgroupData = []
        itemGroupData = []
        current_month_name = calendar.month_name[
            employee_record.get("date_of_joining").month
        ]
        first_day_next_month = datetime.today().replace(day=28) + timedelta(days=4)
        last_day_current_month = (first_day_next_month - timedelta(days=1)).date()
        currentMonthsWorkingDays = 0
        sales_person = frappe.get_list(
            "Sales Person", filters={"employee": employee_name}, fields=["name"]
        )
        sales_person_doc = frappe.get_doc("Sales Person", sales_person[0].get("name"))
        templateDetail = frappe.get_doc(
            "Target Breakdown", employee_record.get("custom_target_template")
        )
        monthlyLeadTarget = templateDetail.get("monthly_lead_target")
        monthlyReVisitTarget = templateDetail.get("monthly_revisit_target")
        [
            itemGroupData.append(
                {
                    "itemGroup": itemGroups.get("item_group"),
                    "target": itemGroups.get("target_per_month"),
                    "target_amount": itemGroups.get("target_amount_per_month"),
                }
            )
            for itemGroups in templateDetail.get("itemgroups")
        ]
        currentMonthsWorkingDays += sum(
            months.working_days
            for months in templateDetail.get("overview", [])
            if months.month == current_month_name
        )
        [
            finalItemgroupData.append(
                {
                    "item_group": data.get("itemGroup"),
                    "uom": "Box",
                    "date": employee_record.get("date_of_joining"),
                    "to_date": last_day_current_month,
                    "target_type": "Template Based",
                    "target": round(data.get("target") / currentMonthsWorkingDays),
                    "target_amount": round(
                        data.get("target_amount") / currentMonthsWorkingDays
                    ),
                    "included_sundays": templateDetail.get("include_sundays"),
                    "consider_holiday_list": templateDetail.get("include_holidays"),
                    "holiday_list": templateDetail.get("holiday_list"),
                }
            )
            for data in itemGroupData
        ]
        for itemgrouptarget in finalItemgroupData:
            sales_person_doc.append(
                "custom_daily_item_group_details",
                itemgrouptarget,
            )
        sales_person_doc.append(
            "custom_lead",
            {
                "date": employee_record.get("date_of_joining"),
                "to": last_day_current_month,
                "including_sundays": templateDetail.get("include_sundays"),
                "consider_holiday_list": templateDetail.get("include_holidays"),
                "holiday_list": templateDetail.get("holiday_list"),
                "target_type": "Template Based",
                "target": round(monthlyLeadTarget / currentMonthsWorkingDays),
            },
        )
        sales_person_doc.append(
            "custom_daily_visit_details",
            {
                "from": employee_record.get("date_of_joining"),
                "to": last_day_current_month,
                "including_sundays": templateDetail.get("include_sundays"),
                "consider_holiday_list": templateDetail.get("include_holidays"),
                "holiday_list": templateDetail.get("holiday_list"),
                "target_type": "Template Based",
                "target": round(monthlyReVisitTarget / currentMonthsWorkingDays),
            },
        )
        sales_person_doc.save()
        frappe.db.commit()


def updateTemplateSPTarget():
    months = [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ]
    doc = frappe.get_doc("Target Settings")
    child_table_data = doc.get("designations")
    isTemplateSalesOfficer = [row.designation for row in child_table_data]
    todayDate = datetime.today().date()
    lastDateofMonth = todayDate + relativedelta(day=31)
    nextMonthFirstdate = lastDateofMonth + timedelta(days=1)
    nextMonthLastdate = nextMonthFirstdate + relativedelta(day=31)
    nextMonth = months[(todayDate + relativedelta(months=1)).month - 1]

    if todayDate == lastDateofMonth:
        salesPersonRecords = frappe.get_list(
            "Sales Person",
            filters={"custom_employee_designation": ["in", isTemplateSalesOfficer]},
            fields=["name", "employee"],
        )
        for salesPersonData in salesPersonRecords:
            workingDays = 0
            monthlyLeadtarget = 0
            monthlyRevisittarget = 0
            itemGroupData = []
            finalItemgroupData = []
            salesPersonRecord = frappe.get_doc(
                "Sales Person", salesPersonData.get("name")
            )
            employeeTargetTemplateName = frappe.get_doc(
                "Employee", salesPersonData.get("employee")
            ).get("custom_target_template")
            employeeTargetTemplateRecord = frappe.get_doc(
                "Target Breakdown", employeeTargetTemplateName
            )
            # Asssigning Values
            for monthtarget in employeeTargetTemplateRecord.get("overview"):
                if monthtarget.month == nextMonth:
                    workingDays += monthtarget.working_days
            for itemgroups in employeeTargetTemplateRecord.get("itemgroups"):
                itemGroupData.append(
                    {
                        "itemGroup": itemgroups.get("item_group"),
                        "target": itemgroups.get("target_per_month"),
                        "target_amount": itemgroups.get("target_amount_per_month"),
                    }
                )
            for items in itemGroupData:
                finalItemgroupData.append(
                    {
                        "item_group": items.get("itemGroup"),
                        "uom": "Box",
                        "date": nextMonthFirstdate,
                        "to_date": nextMonthLastdate,
                        "target_type": "Template Based",
                        "target": round(items.get("target") / workingDays),
                        "target_amount": round(
                            items.get("target_amount") / workingDays
                        ),
                        "included_sundays": employeeTargetTemplateRecord.get(
                            "include_sundays"
                        ),
                        "consider_holiday_list": employeeTargetTemplateRecord.get(
                            "include_holidays"
                        ),
                        "holiday_list": employeeTargetTemplateRecord.get(
                            "holiday_list"
                        ),
                    }
                )
            monthlyLeadtarget += employeeTargetTemplateRecord.get("monthly_lead_target")
            monthlyRevisittarget += employeeTargetTemplateRecord.get(
                "monthly_revisit_target"
            )
            salesPersonRecord.append(
                "custom_lead",
                {
                    "date": nextMonthFirstdate,
                    "to": nextMonthLastdate,
                    "including_sundays": employeeTargetTemplateRecord.get(
                        "include_sundays"
                    ),
                    "consider_holiday_list": employeeTargetTemplateRecord.get(
                        "include_holidays"
                    ),
                    "holiday_list": employeeTargetTemplateRecord.get("holiday_list"),
                    "target_type": "Template Based",
                    "target": round(monthlyLeadtarget / workingDays),
                },
            )
            salesPersonRecord.append(
                "custom_daily_visit_details",
                {
                    "from": nextMonthFirstdate,
                    "to": nextMonthLastdate,
                    "including_sundays": employeeTargetTemplateRecord.get(
                        "include_sundays"
                    ),
                    "consider_holiday_list": employeeTargetTemplateRecord.get(
                        "include_holidays"
                    ),
                    "holiday_list": employeeTargetTemplateRecord.get("holiday_list"),
                    "target_type": "Template Based",
                    "target": round(monthlyRevisittarget / workingDays),
                },
            )
            for finalTargetData in finalItemgroupData:
                salesPersonRecord.append(
                    "custom_daily_item_group_details", finalTargetData
                )
            salesPersonRecord.save()
            frappe.db.commit()
