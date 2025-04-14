import frappe
import calendar
from datetime import datetime, timedelta
from frappe.utils import get_year_ending, get_year_start
from frappe.model.document import Document
from erpnext.setup.doctype.employee.employee import Employee
import frappe.utils
from time import gmtime, strftime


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

    # ********************** Sales Person Target ********************** #
    @frappe.whitelist()
    def updateEmployeeTarget(self):
        updateTarget(
            self.custom_target_allocation,
            self.name,
            self.custom_include_sundays,
            self.custom_consider_holidays,
            self.holiday_list,
            self.custom_item_group_to_be_allocated,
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
    def salesPersonOrderTarget(self):
        doc = frappe.get_doc("Target Settings")
        child_table_data = doc.get("designations")
        isTemplateSalesOfficer = [row.designation for row in child_table_data]
        isSalesOfficer = frappe.db.get_value(
            "Designation", self.designation, "custom_is_salesperson"
        )
        if self.designation in isTemplateSalesOfficer:
            pass
        elif isSalesOfficer:
            final_result = {}
            orderMargin = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": self.designation, "enable": 1},
                "per_order_margin",
            )
            LeadTarget = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": self.designation, "enable": 1},
                "per_day_lead_target",
            )
            RevisitTarget = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": self.designation, "enable": 1},
                "per_day_lead_target",
            )
            DefaultItemGroup = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": self.designation, "enable": 1},
                "default_item_group",
            )
            self.custom_item_group_to_be_allocated = DefaultItemGroup
            if not self.custom_per_order_margin:
                self.custom_per_order_margin = orderMargin
            if len(self.custom_target_allocation) == 0:
                for data in self.calculateDateRange(
                    LeadTarget, RevisitTarget, orderMargin
                ):
                    self.append(
                        "custom_target_allocation",
                        {
                            "from_date": data.get("from_date"),
                            "to_date": data["to_date"],
                            "total_working_days": data["total_working_days"],
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": data["per_day_order_target"],
                        },
                    )
            else:
                if not self.is_new():
                    Data = []
                    for data in self.calculateDateRange(
                        LeadTarget, RevisitTarget, orderMargin
                    ):
                        Data.append(
                            {
                                "from_date": datetime.strptime(
                                    data.get("from_date"), "%Y-%m-%d"
                                ).date(),
                                "to_date": datetime.strptime(
                                    data["to_date"], "%Y-%m-%d"
                                ).date(),
                                "total_working_days": data["total_working_days"],
                                "per_day_lead_target": data["per_day_lead_target"],
                                "per_day_re_visit_target": data[
                                    "per_day_re_visit_target"
                                ],
                                "per_day_order_target": data["per_day_order_target"],
                                "type": "Updated",
                            }
                        )
                    for targetData in self.custom_target_allocation:
                        Data.append(
                            {
                                "from_date": datetime.strptime(
                                    targetData.get("from_date"), "%Y-%m-%d"
                                ).date(),
                                "to_date": datetime.strptime(
                                    targetData.get("to_date"), "%Y-%m-%d"
                                ).date(),
                                "total_working_days": targetData.get(
                                    "total_working_days"
                                ),
                                "per_day_lead_target": targetData.get(
                                    "per_day_lead_target"
                                ),
                                "per_day_re_visit_target": targetData.get(
                                    "per_day_re_visit_target"
                                ),
                                "per_day_order_target": targetData.get(
                                    "per_day_order_target"
                                ),
                            }
                        )
                    cleaned_data = []
                    for i, current_item in enumerate(Data):
                        match_found = False
                        for j, comparison_item in enumerate(Data):
                            if (
                                i != j
                                and current_item["from_date"]
                                == comparison_item["from_date"]
                                and current_item["to_date"]
                                == comparison_item["to_date"]
                            ):
                                if "type" not in current_item:
                                    match_found = True
                                    break
                        if not match_found:
                            cleaned_data.append(current_item)
                    for i, item in enumerate(cleaned_data):
                        for j, compare_item in enumerate(cleaned_data):
                            if i == j:
                                continue
                            if (
                                compare_item["from_date"]
                                <= item["from_date"]
                                <= compare_item["to_date"]
                            ):
                                compare_item["to_date"] = item["from_date"] - timedelta(
                                    days=1
                                )
                                compare_item["total_working_days"] = compare_item[
                                    "total_working_days"
                                ]
                    # Empty the child table
                    self.custom_target_allocation = []
                    for data in cleaned_data:
                        self.append("custom_target_allocation", data)
        else:
            return
        return final_result

    # Update Template Wise target
    @frappe.whitelist()
    def updateTemplatetarget(self):
        current_date = datetime.now().date()
        current_month_name = calendar.month_name[(current_date).month]
        current_year = datetime.now().strftime("%Y")
        first_day_next_month = datetime.today().replace(day=28) + timedelta(days=4)
        last_day_current_month = (first_day_next_month - timedelta(days=1)).date()
        currentMonthsWorkingDays = 0
        templateRecord = frappe.get_doc("Target Breakdown", self.custom_target_template)
        leadTarget = templateRecord.get("monthly_lead_target")
        revisitTarget = templateRecord.get("monthly_revisit_target")
        currentMonthsWorkingDays += sum(
            months.working_days
            for months in templateRecord.get("overview", [])
            if months.month == current_month_name
            and int(months.year) == int(current_year)
        )
        finalItemgroupData = []
        itemGroupData = []
        for itemgroups in templateRecord.get("itemgroups"):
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
                    "date": current_date,
                    "to_date": last_day_current_month,
                    "target_type": "Template Based",
                    "target": round(items.get("target") / currentMonthsWorkingDays),
                    "target_amount": round(
                        items.get("target_amount") / currentMonthsWorkingDays
                    ),
                    "included_sundays": templateRecord.get("include_sundays"),
                    "consider_holiday_list": templateRecord.get("include_holidays"),
                    "holiday_list": templateRecord.get("holiday_list"),
                }
            )
        if currentMonthsWorkingDays > 0:
            salesPersonRecord = frappe.get_doc("Sales Person", {"employee": self.name})
            if salesPersonRecord:
                salesPersonRecord.append(
                    "custom_lead",
                    {
                        "date": current_date,
                        "to": last_day_current_month,
                        "including_sundays": templateRecord.get("include_sundays"),
                        "consider_holiday_list": templateRecord.get("include_holidays"),
                        "holiday_list": templateRecord.get("holiday_list"),
                        "target_type": "Template Based",
                        "target": round(leadTarget / currentMonthsWorkingDays),
                    },
                )
                salesPersonRecord.append(
                    "custom_daily_visit_details",
                    {
                        "from": current_date,
                        "to": last_day_current_month,
                        "including_sundays": templateRecord.get("include_sundays"),
                        "consider_holiday_list": templateRecord.get("include_holidays"),
                        "holiday_list": templateRecord.get("holiday_list"),
                        "target_type": "Template Based",
                        "target": round(revisitTarget / currentMonthsWorkingDays),
                    },
                )
                for finalTargetData in finalItemgroupData:
                    salesPersonRecord.append(
                        "custom_daily_item_group_details", finalTargetData
                    )
                salesPersonRecord.save()
                frappe.db.commit()

    def calculateDateRange(self, LeadTarget, RevisitTarget, orderMargin):
        current_year = datetime.now().strftime("%Y")
        current_year_end_date = get_year_ending(current_year)
        start_date = (
            datetime.now().date()
            if not self.is_new()
            else datetime.strptime(self.date_of_joining, "%Y-%m-%d").date()
        )
        result = []
        if not self.custom_include_sundays and not self.custom_consider_holidays:
            while start_date <= current_year_end_date:
                _, last_day = calendar.monthrange(start_date.year, start_date.month)
                end_of_month = datetime(
                    start_date.year, start_date.month, last_day
                ).date()
                to_date = min(end_of_month, current_year_end_date)
                working_days = sum(
                    1
                    for day in range((to_date - start_date.replace(day=1)).days + 1)
                    if (start_date + timedelta(days=day)).weekday() != 6
                )
                if not self.is_new():
                    result.append(
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": (working_days),
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round((self.ctc / 12) / (working_days)) / orderMargin
                            ),
                        }
                    )
                else:
                    self.append(
                        "custom_target_allocation",
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": (working_days),
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round((self.ctc / 12) / (working_days)) / orderMargin
                            ),
                        },
                    )
                start_date = to_date + timedelta(days=1)
        elif self.custom_consider_holidays and self.custom_include_sundays:
            Employee_holiday_list = frappe.get_doc("Holiday List", self.holiday_list)
            holiday_dates = set()
            sunday_dates = set()
            for data in Employee_holiday_list.get("holidays"):
                holiday_date = data.get("holiday_date")
                if data.get("weekly_off"):
                    sunday_dates.add(holiday_date)
                else:
                    holiday_dates.add(holiday_date)
            while start_date <= current_year_end_date:
                _, last_day = calendar.monthrange(start_date.year, start_date.month)
                end_of_month = datetime(
                    start_date.year, start_date.month, last_day
                ).date()
                to_date = min(end_of_month, current_year_end_date)
                working_days = sum(
                    1
                    for day in range((to_date - start_date.replace(day=1)).days + 1)
                    if (
                        (current_date := start_date + timedelta(days=day)).weekday()
                        == 6
                        or current_date not in holiday_dates
                    )
                )
                if not self.is_new():
                    result.append(
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": working_days,
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round((self.ctc / 12) / (working_days)) / orderMargin
                            ),
                        }
                    )
                else:
                    self.append(
                        "custom_target_allocation",
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": working_days,
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round((self.ctc / 12) / (working_days)) / orderMargin
                            ),
                        },
                    )
                start_date = to_date + timedelta(days=1)
        elif self.custom_consider_holidays and not self.custom_include_sundays:
            Employee_holiday_list = frappe.get_doc("Holiday List", self.holiday_list)
            holiday_dates = set()
            sunday_dates = set()
            for data in Employee_holiday_list.get("holidays"):
                holiday_date = data.get("holiday_date")
                if data.get("weekly_off"):
                    sunday_dates.add(holiday_date)
                else:
                    holiday_dates.add(holiday_date)
            while start_date <= current_year_end_date:
                _, last_day = calendar.monthrange(start_date.year, start_date.month)
                end_of_month = datetime(
                    start_date.year, start_date.month, last_day
                ).date()
                to_date = min(end_of_month, current_year_end_date)
                working_days = sum(
                    1
                    for day in range((to_date - start_date.replace(day=1)).days + 1)
                    if (
                        (current_date := start_date + timedelta(days=day)).weekday()
                        != 6
                        and current_date not in holiday_dates
                    )
                )
                if not self.is_new():
                    result.append(
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": (working_days),
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round((self.ctc / 12) / (working_days)) / orderMargin
                            ),
                        }
                    )
                else:
                    self.append(
                        "custom_target_allocation",
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": (working_days),
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round((self.ctc / 12) / (working_days)) / orderMargin
                            ),
                        },
                    )
                start_date = to_date + timedelta(days=1)
        else:
            while start_date <= current_year_end_date:
                _, last_day = calendar.monthrange(start_date.year, start_date.month)
                end_of_month = datetime(
                    start_date.year, start_date.month, last_day
                ).date()
                to_date = min(end_of_month, current_year_end_date)
                total_days = (to_date - start_date.replace(day=1)).days + 1
                if not self.is_new():
                    result.append(
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": total_days,
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round(self.ctc / 12) / (total_days) / orderMargin
                            ),
                        }
                    )
                else:
                    self.append(
                        "custom_target_allocation",
                        {
                            "from_date": start_date.strftime("%Y-%m-%d"),
                            "to_date": to_date.strftime("%Y-%m-%d"),
                            "total_working_days": total_days,
                            "per_day_lead_target": LeadTarget,
                            "per_day_re_visit_target": RevisitTarget,
                            "per_day_order_target": round(
                                round((self.ctc / 12) / (total_days)) / orderMargin
                            ),
                        },
                    )
                start_date = to_date + timedelta(days=1)
        return result


# Scheduler for Employee Update
"""
This updates the Employee Target Allocation table at the end of the year for Active Employees
"""


@frappe.whitelist()
def update_employee_target():
    todays_date = datetime.now().date()
    current_year = datetime.now().strftime("%Y")
    next_year = str(int(current_year) + 1)
    next_fiscal_year_start_date = get_year_start(next_year)
    next_fiscal_year_end_date = get_year_ending(next_year)
    current_year_end_date = get_year_ending(current_year)

    if todays_date == current_year_end_date:
        employee_records = frappe.db.get_list(
            "Employee", filters={"status": "Active"}, fields=["*"]
        )
        for data in employee_records:
            isSalesPersonDesignation = frappe.db.get_value(
                "Designation", data.designation, "custom_is_salesperson"
            )
            orderMargin = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": data.designation, "enable": 1},
                "per_order_margin",
            )
            LeadTarget = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": data.designation, "enable": 1},
                "per_day_lead_target",
            )
            RevisitTarget = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": data.designation, "enable": 1},
                "per_day_lead_target",
            )
            DefaultItemGroup = frappe.db.get_value(
                "Designation Wise Target",
                {"designation": data.designation, "enable": 1},
                "default_item_group",
            )

            if isSalesPersonDesignation:
                employee_doc = frappe.get_doc("Employee", data.name)
                ctc = employee_doc.get("ctc")
                holiday_list = employee_doc.get("holiday_list")
                includeSundays = employee_doc.get("custom_include_sundays")
                considerHoliday = employee_doc.get("custom_consider_holidays")
                next_year_targets = calculateNextYearDateRange(
                    startDate=next_fiscal_year_start_date,
                    endDate=next_fiscal_year_end_date,
                    LeadTarget=LeadTarget,
                    RevisitTarget=RevisitTarget,
                    DefaultItemGroup=DefaultItemGroup,
                    orderMargin=orderMargin,
                    includeSundays=includeSundays,
                    ctc=ctc,
                )

                frappe.enqueue(
                    add_custom_target_allocation,
                    employee_doc=employee_doc,
                    next_year_targets=next_year_targets,
                )

                sales_person_filter = frappe.db.get_list(
                    "Sales Person",
                    filters={"employee": employee_doc.get("name")},
                    fields=["*"],
                )
                if sales_person_filter:
                    sales_person_doc = frappe.get_doc(
                        "Sales Person", sales_person_filter[0].get("name")
                    )

                    frappe.enqueue(
                        add_sales_person_targets,
                        sales_person_doc=sales_person_doc,
                        next_year_targets=next_year_targets,
                        includeSundays=includeSundays,
                        considerHoliday=considerHoliday,
                        holiday_list=holiday_list,
                    )


def add_custom_target_allocation(employee_doc, next_year_targets):
    for data in next_year_targets:
        employee_doc.append("custom_target_allocation", data)
    employee_doc.save()
    frappe.db.commit()


def add_sales_person_targets(
    sales_person_doc, next_year_targets, includeSundays, considerHoliday, holiday_list
):
    for data in next_year_targets:
        if data.get("per_day_lead_target"):
            sales_person_doc.append(
                "custom_lead",
                {
                    "date": data.get("from_date"),
                    "to": data.get("to_date"),
                    "target": data.get("per_day_lead_target"),
                    "including_sundays": includeSundays,
                    "consider_holiday_list": considerHoliday,
                    "holiday_list": holiday_list,
                },
            )
        if data.get("per_day_re_visit_target"):
            sales_person_doc.append(
                "custom_daily_visit_details",
                {
                    "from": data.get("from_date"),
                    "to": data.get("to_date"),
                    "target": data.get("per_day_re_visit_target"),
                    "including_sundays": includeSundays,
                    "consider_holiday_list": considerHoliday,
                    "holiday_list": holiday_list,
                },
            )
        if data.get("per_day_order_target"):
            sales_person_doc.append(
                "custom_daily_item_group_details",
                {
                    "item_group": data.get("item_group"),
                    "uom": "Box",
                    "date": data.get("from_date"),
                    "to_date": data.get("to_date"),
                    "included_sundays": includeSundays,
                    "consider_holiday_list": considerHoliday,
                    "holiday_list": holiday_list,
                    "target": data.get("per_day_order_target"),
                },
            )
    sales_person_doc.save()
    frappe.db.commit()


def calculateNextYearDateRange(
    startDate,
    endDate,
    LeadTarget,
    RevisitTarget,
    DefaultItemGroup,
    orderMargin,
    includeSundays,
    ctc,
):
    result = []
    if not includeSundays:
        while startDate <= endDate:
            _, last_day = calendar.monthrange(startDate.year, startDate.month)
            end_of_month = datetime(startDate.year, startDate.month, last_day).date()
            to_date = min(end_of_month, endDate)
            working_days = sum(
                1
                for day in range((to_date - startDate.replace(day=1)).days + 1)
                if (startDate + timedelta(days=day)).weekday() != 6
            )
            result.append(
                {
                    "from_date": startDate.strftime("%Y-%m-%d"),
                    "to_date": to_date.strftime("%Y-%m-%d"),
                    "total_working_days": working_days,
                    "per_day_lead_target": LeadTarget,
                    "per_day_re_visit_target": RevisitTarget,
                    "per_day_order_target": round(
                        round((ctc / 12) / working_days) / orderMargin
                    ),
                    "item_group": DefaultItemGroup,
                }
            )
            startDate = to_date + timedelta(days=1)
    else:
        while startDate <= endDate:
            _, last_day = calendar.monthrange(startDate.year, startDate.month)
            end_of_month = datetime(startDate.year, startDate.month, last_day).date()
            to_date = min(end_of_month, endDate)
            total_days = (to_date - startDate.replace(day=1)).days + 1
            result.append(
                {
                    "from_date": startDate.strftime("%Y-%m-%d"),
                    "to_date": to_date.strftime("%Y-%m-%d"),
                    "total_working_days": total_days,
                    "per_day_lead_target": LeadTarget,
                    "per_day_re_visit_target": RevisitTarget,
                    "per_day_order_target": round(
                        round((ctc / 12) / total_days) / orderMargin
                    ),
                    "item_group": DefaultItemGroup,
                }
            )
            startDate = to_date + timedelta(days=1)
    return result


# Updating Employee will also update Sales Person target
def updateTarget(
    targetSummary, employeeId, includeSundays, considerHolidays, HolidayList, itemGroup
):
    salesPersonname = frappe.db.get_value(
        "Sales Person", {"employee": employeeId}, "name"
    )
    if salesPersonname:
        salesPersonDoc = frappe.get_doc("Sales Person", salesPersonname)
        if salesPersonDoc:
            salesPersonDoc.custom_lead = []
            salesPersonDoc.custom_daily_visit_details = []
            salesPersonDoc.custom_daily_item_group_details = []
            for data in targetSummary:
                if data.get("per_day_lead_target"):
                    salesPersonDoc.append(
                        "custom_lead",
                        {
                            "date": data.get("from_date"),
                            "to": data.get("to_date"),
                            "target": data.get("per_day_lead_target"),
                            "target_type": "Updated CTC Based",
                            "including_sundays": includeSundays,
                            "consider_holiday_list": considerHolidays,
                            "holiday_list": HolidayList,
                        },
                    )
                if data.get("per_day_re_visit_target"):
                    salesPersonDoc.append(
                        "custom_daily_visit_details",
                        {
                            "from": data.get("from_date"),
                            "to": data.get("to_date"),
                            "target": data.get("per_day_re_visit_target"),
                            "target_type": "Updated CTC Based",
                            "including_sundays": includeSundays,
                            "consider_holiday_list": considerHolidays,
                            "holiday_list": HolidayList,
                        },
                    )
                if data.get("per_day_order_target"):
                    salesPersonDoc.append(
                        "custom_daily_item_group_details",
                        {
                            "item_group": itemGroup,
                            "uom": "Box",
                            "date": data.get("from_date"),
                            "to_date": data.get("to_date"),
                            "included_sundays": includeSundays,
                            "consider_holiday_list": considerHolidays,
                            "holiday_list": HolidayList,
                            "target": data.get("per_day_order_target"),
                            "target_type": "Updated CTC Based",
                        },
                    )
            salesPersonDoc.save()
            frappe.db.commit()


@frappe.whitelist()
def employee_details(employee_name):
    employee_record = frappe.get_doc("Employee", employee_name)
    sales_person = frappe.get_list(
        "Sales Person", filters={"employee": employee_name}, fields=["name"]
    )
    sales_person_doc = frappe.get_doc("Sales Person", sales_person[0].get("name"))
    if employee_record.get("custom_target_allocation"):
        for data in employee_record.get("custom_target_allocation"):
            if data.get("per_day_lead_target"):
                sales_person_doc.set("custom_lead", [])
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
                sales_person_doc.set("custom_daily_visit_details", [])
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
                sales_person_doc.set("custom_daily_item_group_details", [])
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


@frappe.whitelist()
def create_credit_limit(employee, credit_limit):
    if not credit_limit:
        frappe.throw(
            "Please set the CTC for the employee before assigning a credit limit."
        )

    today = datetime.today()
    last_day_of_month = calendar.monthrange(today.year, today.month)[1]
    valid_till_date = datetime(today.year, today.month, last_day_of_month)
    employee_doc = frappe.get_doc("Employee", employee)
    designation = frappe.get_doc("Designation", employee_doc.designation)
    is_salesperson = designation.custom_is_salesperson
    sales_person_name = None
    if is_salesperson:
        sales_person_name = frappe.db.get_value(
            "Sales Person", {"employee": employee}, "name"
        )
        if not sales_person_name:
            frappe.throw(f"No Sales Person found linked to Employee {employee}")

    existing_credit_limit = frappe.get_value(
        "Credit Limit",
        {"reference_doctype": "Sales Person", "reference_name": sales_person_name},
        "name",
    )
    if existing_credit_limit:
        credit_limit_doc = frappe.get_doc("Credit Limit", existing_credit_limit)
        credit_limit_doc.credit_limit = int(credit_limit) / 12
        credit_limit_doc.description = f"Updated based on CTC of {credit_limit}"
        credit_limit_doc.valid_till = valid_till_date
        credit_limit_doc.save()
        frappe.db.commit()
        return "Credit limit updated successfully!"
    else:
        credit_limit_data = {
            "doctype": "Credit Limit",
            "credit_limit": int(credit_limit) / 12,
            "description": f"Assigned based on CTC of {credit_limit}",
            "reference_doctype": "Employee",
            "reference_name": employee_doc.get("name") or None,
            "valid_till": valid_till_date,
        }

        credit_limit_doc = frappe.get_doc(credit_limit_data)
        credit_limit_doc.insert()
        frappe.db.commit()

        return "Credit limit assigned successfully!"


@frappe.whitelist()
def update_credit_limit_enque():
    frappe.enqueue(
        "padmavati_crm.public.py.employee.update_credit_limit_valid_till",
        job_name="Update Credit Limit Valid Till",
    )


@frappe.whitelist()
def update_credit_limit_valid_till():
    credit_limit_docs = frappe.get_all("Credit Limit", fields=["name"])

    today = datetime.today()
    last_day_of_month = calendar.monthrange(today.year, today.month)[1]
    new_valid_till = datetime(today.year, today.month, last_day_of_month)

    for credit_limit in credit_limit_docs:
        credit_limit_doc = frappe.get_doc("Credit Limit", credit_limit.name)
        credit_limit_doc.valid_till = new_valid_till
        credit_limit_doc.save()

    frappe.db.commit()


@frappe.whitelist()
def allocate_credit_limit():
    current_date = datetime.now()
    yesterday_date = (current_date - timedelta(days=1)).date()
    current_month = current_date.month
    current_year = current_date.year
    days_in_month = calendar.monthrange(current_year, current_month)[1]
    creditLimitSettings = frappe.get_doc("Target Settings")
    child_table_data = creditLimitSettings.get("designations")
    creditLimitDesignations = [row.designation for row in child_table_data]
    employee_records = frappe.get_list(
        "Employee",
        filters={"status": "Active", "designation": ["in", creditLimitDesignations]},
        fields=["name"],
    )
    if employee_records:
        for employee in employee_records:
            employee_base_salary = frappe.db.get_value(
                "Salary Structure Assignment",
                {"employee": employee.get("name")},
                "base",
            )
            employeeAttendanceStatus = frappe.get_list(
                "Attendance",
                filters={
                    "employee": employee.get("name"),
                    "attendance_date": yesterday_date,
                },
                fields=["*"],
            )
            if employee_base_salary:
                employee_doc = frappe.get_doc("Employee", employee.get("name"))
                per_day_credit = 0
                remarks = None
                daily_credit = round(employee_base_salary / days_in_month)
                if employeeAttendanceStatus:
                    status = employeeAttendanceStatus[0].get("status")
                    if status == "Present":
                        per_day_credit = daily_credit
                    elif status == "Half Day":
                        per_day_credit = daily_credit / 2
                    elif status in ["Absent", "Leave"]:
                        per_day_credit = 0
                    else:
                        status = "Unknown"
                        per_day_credit = 0
                    remarks = (
                        f"""Dear {employee_doc.employee_name},You were marked {status} on {yesterday_date}.💳 Your credit limit for the day has been set to ₹{per_day_credit} based on your attendance."""
                    )
                else:
                    status = "Not Available"
                    per_day_credit = 0
                    remarks = (
                        "No attendance record was found for yesterday, so no credit was allocated."
                    )
                employee_doc.custom_credit_limit += per_day_credit
                creditLimitEntry = frappe.new_doc("Credit limit Entry")
                creditLimitEntry.type = "Allotted"
                creditLimitEntry.employee = employee_doc.name
                creditLimitEntry.entry_date = current_date.date()
                creditLimitEntry.salary_component = "Basic"
                creditLimitEntry.basic_salary = employee_base_salary
                creditLimitEntry.record_id = (
                    employeeAttendanceStatus[0].get("name") if employeeAttendanceStatus else None
                )
                creditLimitEntry.status = status
                creditLimitEntry.allotted_credit = per_day_credit
                creditLimitEntry.remarks = remarks
                creditLimitEntry.insert()
                employee_doc.save()
                frappe.db.commit()
