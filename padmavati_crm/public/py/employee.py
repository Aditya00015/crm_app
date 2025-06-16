import frappe
import calendar
from datetime import datetime, timedelta
from frappe.utils import get_year_ending, get_year_start
from erpnext.setup.doctype.employee.employee import Employee
from padmavati_crm.padmavati_crm.doctype.target_breakdown.target_breakdown import (
    getWorkingDays,
)


class CustomEmployee(Employee):
    def on_update(self):
        if self.has_value_changed("custom_from_time") or self.has_value_changed(
            "custom_to_time"
        ):
            self.update_employee_appointment()
        super().on_update()

    def update_employee_appointment(self):

        if self.custom_from_time and self.custom_to_time:

            # Check for an existing Employee Appointment record
            existing_record = frappe.db.exists(
                "Employee Appointment", {"user_name": self.employee_name}
            )

            if existing_record:
                # Update the existing record
                appointment_doc = frappe.get_doc(
                    "Employee Appointment", existing_record
                )
                appointment_doc.from_time = self.custom_from_time
                appointment_doc.to_time = self.custom_to_time
                appointment_doc.user_id = self.user_id
                appointment_doc.save(ignore_permissions=True)
            else:
                # Create a new record if none exists
                print("No existing record found. Creating a new one.")
                new_appointment = frappe.new_doc("Employee Appointment")
                new_appointment.user_name = self.employee_name
                new_appointment.user_id = self.user_id
                new_appointment.from_time = self.custom_from_time
                new_appointment.to_time = self.custom_to_time
                new_appointment.insert(ignore_permissions=True)

            # Commit changes to the database
            frappe.db.commit()

    @frappe.whitelist()
    def targetTemplatePreview(self):
        current_month_name = calendar.month_name[
            datetime.strptime(self.get("date_of_joining"), "%Y-%m-%d").month
        ]
        current_year = datetime.now().strftime("%Y")
        currentMonthsWorkingDays = 0
        itemGroupData = []
        first_day_next_month = datetime.today().replace(day=28) + timedelta(days=4)
        last_day_current_month = (first_day_next_month - timedelta(days=1)).date()
        templateRecord = frappe.get_doc("Target Breakdown", self.custom_target_template)
        currentMonthsWorkingDays += sum(
            months.working_days
            for months in templateRecord.get("overview", [])
            if months.month == current_month_name
            and int(months.year) == int(current_year)
        )
        if currentMonthsWorkingDays > 0:
            [
                itemGroupData.append(
                    {
                        "itemGroup": itemGroups.get("item_group"),
                        "target": round(
                            itemGroups.get("target_per_month")
                            / currentMonthsWorkingDays
                        ),
                        "from": self.date_of_joining,
                        "to": last_day_current_month,
                    }
                )
                for itemGroups in templateRecord.get("itemgroups")
            ]
            context = {"month": current_month_name, "itemData": itemGroupData}
            return frappe.render_template(
                "templates/includes/targetTemplatePreview.html", context
            )

    @frappe.whitelist()
    def fetchSundaysForSalesPerson(self):
        doc = frappe.get_doc("Target Settings")
        child_table_data = doc.get("designations")
        isTemplateSalesOfficer = [row.designation for row in child_table_data]
        isSalesOfficer = frappe.db.get_value(
            "Designation", self.designation, "custom_is_salesperson"
        )
        if self.designation in isTemplateSalesOfficer:
            return "Template Assign"
        elif isSalesOfficer:
            self.custom_include_sundays = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": self.designation, "enable": 1},
                "include_sundays",
            )
            self.custom_consider_holidays = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": self.designation, "enable": 1},
                "consider_holidays",
            )
            self.db_set("custom_target_template", None)
            return "Designation Wise Assignment"

    @frappe.whitelist()
    def updateTemplatetarget(self):
        currentDate = datetime.today().date()
        record_name = frappe.db.exists(
            "Target Assignment",
            {
                "employee": self.name,
                "fromdate": ["<=", currentDate],
                "to_date": [">=", currentDate]
            }
        )
        if record_name:
            return "Target Allocated Already!"
        salesAssignmentRecord = frappe.new_doc("Target Assignment")
        itemGroupData = []
        currentMonthsWorkingDays = 0
        sales_person = frappe.get_list(
            "Sales Person", filters={"employee": self.name}, fields=["name"]
        )
        first_day_next_month = datetime.today().replace(day=28) + timedelta(days=4)
        last_day_current_month = (
            first_day_next_month.replace(day=1) - timedelta(days=1)
        ).date()
        yesterdayDate = currentDate - timedelta(days=1)
        currentMonthName = datetime.today().strftime("%B")
        currentYear = datetime.now().strftime("%Y")
        if self.custom_target_template:
            targetAssignmentRecord = frappe.get_list(
                "Target Assignment",
                filters={
                    "employee": self.name,
                    "target_type": "Template Based",
                    "fromdate": ["<", currentDate],
                    "to_date": [">=", currentDate],
                },
                fields=["name"],
            )
            templateDetail = frappe.get_doc(
                "Target Breakdown", self.get("custom_target_template")
            )
            # Calculating current month working days
            currentMonthsWorkingDays += sum(
                months.working_days
                for months in templateDetail.get("overview", [])
                if months.month == currentMonthName
            )
            [
                itemGroupData.append(
                    {
                        "items": itemGroups.get("item_group"),
                        "uom": itemGroups.get("uom"),
                        "target": round(
                            itemGroups.get("target_per_month")
                            / currentMonthsWorkingDays
                        ),
                        "target_amount": round(
                            itemGroups.get("target_amount_per_month")
                            / currentMonthsWorkingDays
                        ),
                    }
                )
                for itemGroups in templateDetail.get("itemgroups")
            ]
            # Old Record Update
            if targetAssignmentRecord:
                targetAssignmentRecordDets = frappe.get_doc(
                    "Target Assignment", targetAssignmentRecord[0].get("name")
                )
                targetAssignmentRecordDets.to_date = yesterdayDate
                targetAssignmentRecordDets.save()
                frappe.db.commit()
            salesAssignmentRecord.target_based_on = templateDetail.get(
                "target_based_on"
            )
            salesAssignmentRecord.employee = self.name
            salesAssignmentRecord.sales_person_id = sales_person[0].get("name")
            salesAssignmentRecord.fromdate = currentDate
            salesAssignmentRecord.to_date = last_day_current_month
            salesAssignmentRecord.holiday_list = templateDetail.get("holiday_list")
            salesAssignmentRecord.target_type = "Template Based"
            salesAssignmentRecord.including_sundays = templateDetail.get(
                "include_sundays"
            )
            salesAssignmentRecord.working_on_holidays = templateDetail.get(
                "include_holidays"
            )
            salesAssignmentRecord.salary_per_month = templateDetail.get(
                "per_month_salary"
            )
            salesAssignmentRecord.daily_lead_target = round(
                templateDetail.get("monthly_lead_target") / currentMonthsWorkingDays
            )
            salesAssignmentRecord.daily_revisit_target = round(
                templateDetail.get("monthly_revisit_target") / currentMonthsWorkingDays
            )
            for itemgrouptarget in itemGroupData:
                salesAssignmentRecord.append(
                    "daily_item_target",
                    itemgrouptarget,
                )
            salesAssignmentRecord.save()
            frappe.db.commit()
            return "Target Has Been Allocated Successfully!"
        elif not self.custom_target_template:
            targetAssignmentRecord = frappe.get_list(
                "Target Assignment",
                filters={
                    "employee": self.name,
                    "target_type": "Designation Based",
                    "fromdate": ["<", currentDate],
                    "to_date": [">=", currentDate],
                },
                fields=["name"],
            )
            designation_wise_target_record = frappe.get_doc(
                "Designation Wise Target",
                {"designation": self.designation, "enable": 1},
            )
            currentMonthsWorkingDays += getWorkingDays(
                self.holiday_list,
                designation_wise_target_record.get("include_sundays"),
                designation_wise_target_record.get("consider_holidays"),
            )
            [
                itemGroupData.append(
                    {
                        "items": itemGroups.get("items"),
                        "uom": itemGroups.get("uom"),
                        "target": round(
                            ((self.ctc / 12) / currentMonthsWorkingDays)
                            / itemGroups.get("margin")
                        ),
                        "target_amount": itemGroups.get("amount__per_day_"),
                    }
                )
                for itemGroups in designation_wise_target_record.get("items")
            ]
            if targetAssignmentRecord:
                targetAssignmentRecordDets = frappe.get_doc(
                    "Target Assignment", targetAssignmentRecord[0].get("name")
                )
                targetAssignmentRecordDets.to_date = yesterdayDate
                targetAssignmentRecordDets.save()
                frappe.db.commit()
            salesAssignmentRecord.target_based_on = designation_wise_target_record.get(
                "target_based_on"
            )
            salesAssignmentRecord.employee = self.name
            salesAssignmentRecord.sales_person_id = sales_person[0].get("name")
            salesAssignmentRecord.fromdate = currentDate
            salesAssignmentRecord.to_date = last_day_current_month
            salesAssignmentRecord.holiday_list = self.holiday_list
            salesAssignmentRecord.target_type = "Designation Based"
            salesAssignmentRecord.including_sundays = (
                designation_wise_target_record.get("include_sundays")
            )
            salesAssignmentRecord.working_on_holidays = (
                designation_wise_target_record.get("consider_holidays")
            )
            salesAssignmentRecord.salary_per_month = round(self.ctc / 12)
            salesAssignmentRecord.daily_lead_target = (
                designation_wise_target_record.get("per_day_lead_target")
            )
            salesAssignmentRecord.daily_revisit_target = (
                designation_wise_target_record.get("per_day_revisit_target")
            )
            for itemgrouptarget in itemGroupData:
                salesAssignmentRecord.append(
                    "daily_item_target",
                    itemgrouptarget,
                )
            salesAssignmentRecord.save()
            frappe.db.commit()
            return "Target Has Been Allocated Successfully!"
