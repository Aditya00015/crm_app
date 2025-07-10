import frappe
import calendar
from frappe import enqueue
from frappe.utils import today
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta
from padmavati_crm.padmavati_crm.doctype.target_breakdown.target_breakdown import (
    getWorkingDays,
    workingDaysInMonth,
)


def SalesPerson_enqueue(doc, event):
    enqueue(
        "padmavati_crm.public.py.salesPerson.employee_details",
        queue="long",
        employee_name=doc.employee,
    )


def employee_details(employee_name):
    employee_record = frappe.get_doc("Employee", employee_name)
    salesAssignmentRecord = frappe.new_doc("Target Assignment")
    finalItemgroupData = []
    itemGroupData = []
    current_month_name = calendar.month_name[
        employee_record.get("date_of_joining").month
    ]
    first_day_next_month = datetime.today().replace(day=28) + timedelta(days=4)
    last_day_current_month = (
        first_day_next_month.replace(day=1) - timedelta(days=1)
    ).date()
    currentMonthsWorkingDays = 0
    sales_person = frappe.get_list(
        "Sales Person", filters={"employee": employee_name}, fields=["name"]
    )
    if not employee_record.get("custom_target_template"):
        sales_person = frappe.get_list(
            "Sales Person", filters={"employee": employee_name}, fields=["name"]
        )
        designation_wise_target_record = frappe.get_doc(
            "Designation Wise Target",
            {"designation": employee_record.get("designation"), "enable": 1},
        )
        currentMonthsWorkingDays += getWorkingDays(
            employee_record.get("holiday_list"),
            designation_wise_target_record.get("include_sundays"),
            designation_wise_target_record.get("consider_holidays"),
        )
        [
            itemGroupData.append(
                {
                    "items": itemGroups.get("items"),
                    "uom": itemGroups.get("uom"),
                    "target": round(
                        ((employee_record.get("ctc") / 12) / currentMonthsWorkingDays)
                        / itemGroups.get("margin")
                    ),
                    "target_amount": itemGroups.get("amount__per_day_"),
                }
            )
            for itemGroups in designation_wise_target_record.get("items")
        ]
        # Appending Records to target assignment record
        salesAssignmentRecord.target_based_on = designation_wise_target_record.get(
            "target_based_on"
        )
        salesAssignmentRecord.employee = employee_record.get("name")
        salesAssignmentRecord.sales_person_id = sales_person[0].get("name")
        salesAssignmentRecord.fromdate = employee_record.get("date_of_joining")
        salesAssignmentRecord.to_date = last_day_current_month
        salesAssignmentRecord.holiday_list = employee_record.get("holiday_list")
        salesAssignmentRecord.target_type = "Designation Based"
        salesAssignmentRecord.including_sundays = designation_wise_target_record.get(
            "include_sundays"
        )
        salesAssignmentRecord.working_on_holidays = designation_wise_target_record.get(
            "consider_holidays"
        )
        salesAssignmentRecord.salary_per_month = employee_record.get("ctc") / 12
        salesAssignmentRecord.daily_lead_target = designation_wise_target_record.get(
            "per_day_lead_target"
        )
        salesAssignmentRecord.daily_revisit_target = designation_wise_target_record.get(
            "per_day_revisit_target"
        )
        for itemGrouptarget in itemGroupData:
            salesAssignmentRecord.append("daily_item_target", itemGrouptarget)
        salesAssignmentRecord.save()
        frappe.db.commit()
    elif employee_record.get("custom_target_template"):
        salesAssignmentRecord = frappe.new_doc("Target Assignment")
        finalItemgroupData = []
        itemGroupData = []
        current_month_name = calendar.month_name[
            employee_record.get("date_of_joining").month
        ]
        first_day_next_month = datetime.today().replace(day=28) + timedelta(days=4)
        last_day_current_month = (
            first_day_next_month.replace(day=1) - timedelta(days=1)
        ).date()
        currentMonthsWorkingDays = 0
        sales_person = frappe.get_list(
            "Sales Person", filters={"employee": employee_name}, fields=["name"]
        )
        templateDetail = frappe.get_doc(
            "Target Breakdown", employee_record.get("custom_target_template")
        )
        [
            itemGroupData.append(
                {
                    "items": itemGroups.get("item_group"),
                    "uom": itemGroups.get("uom"),
                    "target": itemGroups.get("target_per_month"),
                    "target_amount": itemGroups.get("target_amount_per_month"),
                }
            )
            for itemGroups in templateDetail.get("itemgroups")
        ]
        # Calculating current month working days
        currentMonthsWorkingDays += sum(
            months.working_days
            for months in templateDetail.get("overview", [])
            if months.month == current_month_name
        )
        # Logic to calculate item groups
        [
            finalItemgroupData.append(
                {
                    "items": data.get("items"),
                    "uom": data.get("uom"),
                    "target": round(data.get("target") / currentMonthsWorkingDays),
                    "target_amount": round(
                        data.get("target_amount") / currentMonthsWorkingDays
                    ),
                }
            )
            for data in itemGroupData
        ]
        # Appending Records to target assignment record
        salesAssignmentRecord.target_based_on = templateDetail.get("target_based_on")
        salesAssignmentRecord.employee = employee_record.get("name")
        salesAssignmentRecord.sales_person_id = sales_person[0].get("name")
        salesAssignmentRecord.fromdate = employee_record.get("date_of_joining")
        salesAssignmentRecord.to_date = last_day_current_month
        salesAssignmentRecord.holiday_list = templateDetail.get("holiday_list")
        salesAssignmentRecord.target_type = "Template Based"
        salesAssignmentRecord.including_sundays = templateDetail.get("include_sundays")
        salesAssignmentRecord.working_on_holidays = templateDetail.get(
            "include_holidays"
        )
        salesAssignmentRecord.salary_per_month = templateDetail.get("per_month_salary")
        salesAssignmentRecord.daily_lead_target = templateDetail.get("monthly_lead_target") 
        salesAssignmentRecord.daily_revisit_target = templateDetail.get("monthly_revisit_target") 
        salesAssignmentRecord.daily_amount_target = round(templateDetail.get("monthly_amount_target") / currentMonthsWorkingDays, 2)
        for itemgrouptarget in finalItemgroupData:
            salesAssignmentRecord.append(
                "daily_item_target",
                itemgrouptarget,
            )
        salesAssignmentRecord.save()
        frappe.db.commit()


def updateTarget():
    today_date = datetime.today().date()
    last_date_of_month = today_date + relativedelta(day=31)

    if today_date != last_date_of_month:
        return
    next_month_first_date = last_date_of_month + timedelta(days=1)
    next_month = next_month_first_date.strftime("%B")
    current_year = int(next_month_first_date.strftime("%Y"))
    next_month_last_date = next_month_first_date + relativedelta(day=31)

    target_settings = frappe.get_doc("Target Settings")
    target_based_designations = [
        row.designation for row in target_settings.get("designations")
    ]

    designation_based_designations = [
        row.designation
        for row in frappe.get_list(
            "Designation Wise Target", filters={"enable": 1}, fields=["designation"]
        )
    ]

    employees = frappe.get_list(
        "Employee", filters={"status": "Active", "ctc": ["is", "set"]}, fields=["*"]
    )

    for employee in employees:
        designation = employee.get("designation")
        holiday_list = employee.get("holiday_list")
        ctc = employee.get("ctc")
        item_group_data = []
        working_days = 0

        sales_person = frappe.get_list(
            "Sales Person", filters={"employee": employee.get("name")}, fields=["name"]
        )
        if not sales_person:
            continue

        # Template-Based Logic
        if designation in target_based_designations and employee.get(
            "custom_target_template"
        ):
            target_template = employee.get("custom_target_template")
            target_record = frappe.get_doc("Target Breakdown", target_template)

            working_days = sum(
                row.working_days
                for row in target_record.get("overview", [])
                if row.month == next_month
            )

            for row in target_record.get("itemgroups"):
                item_group_data.append(
                    {
                        "items": row.get("item_group"),
                        "uom": row.get("uom"),
                        "target": round(row.get("target_per_month") / working_days),
                        "target_amount": round(
                            row.get("target_amount_per_month") / working_days
                        ),
                    }
                )

            assignment = frappe.new_doc("Target Assignment")
            assignment.target_based_on = target_record.get("target_based_on")
            assignment.employee = employee.get("name")
            assignment.sales_person_id = sales_person[0].get("name")
            assignment.fromdate = next_month_first_date
            assignment.to_date = next_month_last_date
            assignment.holiday_list = target_record.get("holiday_list")
            assignment.target_type = "Template Based"
            assignment.including_sundays = target_record.get("include_sundays")
            assignment.working_on_holidays = target_record.get("include_holidays")
            assignment.salary_per_month = target_record.get("per_month_salary")
            assignment.daily_lead_target = target_record.get("monthly_lead_target")
            assignment.daily_revisit_target = target_record.get("monthly_revisit_target")
            assignment.daily_amount_target = round(
                target_record.get("monthly_amount_target") / working_days, 2
            )
        # Designation-Based Logic
        elif designation in designation_based_designations:
            designation_target_list = frappe.get_list(
                "Designation Wise Target",
                filters={"designation": designation, "enable": 1},
                fields=["name"],
            )
            if not designation_target_list:
                continue

            designation_target = frappe.get_doc(
                "Designation Wise Target", designation_target_list[0].name
            )

            working_days = workingDaysInMonth(
                month=next_month,
                year=current_year,
                includeSundays=designation_target.get("include_sundays"),
                includeHolidays=designation_target.get("consider_holidays"),
                holidayList=holiday_list,
            )

            for row in designation_target.get("items"):
                item_group_data.append(
                    {
                        "items": row.get("items"),
                        "uom": row.get("uom"),
                        "target": round(
                            ((ctc / 12) / working_days) / row.get("margin")
                        ),
                        "target_amount": row.get("amount__per_day_"),
                    }
                )

            assignment = frappe.new_doc("Target Assignment")
            assignment.target_based_on = designation_target.get("target_based_on")
            assignment.employee = employee.get("name")
            assignment.sales_person_id = sales_person[0].get("name")
            assignment.fromdate = next_month_first_date
            assignment.to_date = next_month_last_date
            assignment.holiday_list = holiday_list
            assignment.target_type = "Designation Based"
            assignment.including_sundays = designation_target.get("include_sundays")
            assignment.working_on_holidays = designation_target.get("consider_holidays")
            assignment.salary_per_month = ctc / 12
            assignment.daily_lead_target = designation_target.get("per_day_lead_target")
            assignment.daily_revisit_target = designation_target.get(
                "per_day_revisit_target"
            )

        else:
            continue
        for item in item_group_data:
            assignment.append("daily_item_target", item)

        assignment.save()
        frappe.db.commit()


def allocateImmediateTarget(record):
    targetDistribution = frappe.get_doc("Target Distribution", record)
    distribution_from = targetDistribution.get("from_date")
    distribution_to = targetDistribution.get("to_date")
    if targetDistribution.get("target_to") == "Sales Person":

        for data in targetDistribution.get("itemgroups"):
            # Trimming overlapping records
            assignment_records = frappe.get_list(
                "Target Assignment",
                filters={
                    "sales_person_id": data.get("sales_person__designation"),
                    "fromdate": ["<=", distribution_to],
                    "to_date": [">=", distribution_from],
                },
                fields=["name", "fromdate", "to_date"],
            )

            if assignment_records:
                for assignment in assignment_records:
                    updated = False
                    doc = frappe.get_doc("Target Assignment", assignment.name)

                    if (
                        doc.fromdate < distribution_from
                        and doc.to_date >= distribution_from
                    ):
                        doc.to_date = distribution_from - timedelta(days=1)
                        updated = True

                    if (
                        doc.to_date > distribution_to
                        and doc.fromdate <= distribution_to
                    ):
                        doc.fromdate = distribution_to + timedelta(days=1)
                        updated = True

                    if updated:
                        doc.save()
                        frappe.db.commit()

            newTargetAssignment = frappe.new_doc("Target Assignment")
            newTargetAssignment.employee = frappe.db.get_value(
                "Sales Person", data.get("sales_person__designation"), "employee"
            )
            newTargetAssignment.sales_person_id = data.get("sales_person__designation")
            newTargetAssignment.fromdate = distribution_from
            newTargetAssignment.to_date = distribution_to
            newTargetAssignment.target_type = "Occasion Based"
            newTargetAssignment.including_sundays = targetDistribution.get(
                "include_sundays"
            )
            newTargetAssignment.working_on_holidays = targetDistribution.get(
                "consider_holiday_list"
            )
            newTargetAssignment.daily_lead_target = targetDistribution.get(
                "lead_target_per_day"
            )
            newTargetAssignment.daily_revisit_target = targetDistribution.get(
                "revisit_target_per_day"
            )
            newTargetAssignment.target_based_on = targetDistribution.get(
                "target_based_on"
            )

            newTargetAssignment.append(
                "daily_item_target",
                {
                    "target_to": "Sales Person",
                    "target_based_on": targetDistribution.get("target_based_on"),
                    "items": data.get("item__item_group"),
                    "uom": data.get("uom"),
                    "target": data.get("target__per_day_"),
                    "target_amount": data.get("amount__per_day_"),
                },
            )

            newTargetAssignment.save()
            frappe.db.commit()
    elif targetDistribution.get("target_to") == "Designation":
        for data in targetDistribution.get("itemgroups"):
            employeeRecords = frappe.get_list(
                "Employee",
                filters={
                    "status": "Active",
                    "designation": data.get("sales_person__designation"),
                },
                fields=["name"],
            )
            if employeeRecords:
                for employeeData in employeeRecords:
                    assignment_records = frappe.get_list(
                        "Target Assignment",
                        filters={
                            "employee": employeeData.get("name"),
                            "fromdate": ["<=", distribution_to],
                            "to_date": [">=", distribution_from],
                        },
                        fields=["name", "fromdate", "to_date"],
                    )
                    if assignment_records:
                        for assignment in assignment_records:
                            updated = False
                            doc = frappe.get_doc("Target Assignment", assignment.name)

                            if (
                                doc.fromdate < distribution_from
                                and doc.to_date >= distribution_from
                            ):
                                doc.to_date = distribution_from - timedelta(days=1)
                                updated = True

                            if (
                                doc.to_date > distribution_to
                                and doc.fromdate <= distribution_to
                            ):
                                doc.fromdate = distribution_to + timedelta(days=1)
                                updated = True

                            if updated:
                                doc.save()
                                frappe.db.commit()
                    newTargetAssignment = frappe.new_doc("Target Assignment")
                    newTargetAssignment.employee = employeeData.get("name")
                    newTargetAssignment.sales_person_id = frappe.db.get_value(
                        "Sales Person", {"employee": employeeData.get("name")}, "name"
                    )
                    newTargetAssignment.fromdate = distribution_from
                    newTargetAssignment.to_date = distribution_to
                    newTargetAssignment.target_type = "Occasion Based"
                    newTargetAssignment.including_sundays = targetDistribution.get(
                        "include_sundays"
                    )
                    newTargetAssignment.working_on_holidays = targetDistribution.get(
                        "consider_holiday_list"
                    )
                    newTargetAssignment.daily_lead_target = targetDistribution.get(
                        "lead_target_per_day"
                    )
                    newTargetAssignment.daily_revisit_target = targetDistribution.get(
                        "revisit_target_per_day"
                    )
                    newTargetAssignment.target_based_on = targetDistribution.get(
                        "target_based_on"
                    )

                    newTargetAssignment.append(
                        "daily_item_target",
                        {
                            "target_to": "Sales Person",
                            "target_based_on": targetDistribution.get(
                                "target_based_on"
                            ),
                            "items": data.get("item__item_group"),
                            "uom": data.get("uom"),
                            "target": data.get("target__per_day_"),
                            "target_amount": data.get("amount__per_day_"),
                        },
                    )

                    newTargetAssignment.save()
                    frappe.db.commit()
