import frappe
from frappe.model.document import Document
from datetime import datetime, timedelta, date
from frappe.utils import get_year_ending, get_year_start


class SalesPersonTargetTemplate(Document):
    def validate(self):
        current_year = datetime.now().strftime("%Y")
        next_year = str(int(current_year) + 1)
        current_fiscal_year_end_date = date(2025,12,31)
        next_fiscal_year_start_date = get_year_start(next_year)
        next_fiscal_year_end_date = get_year_ending(next_year)

        if date(2025,12,31) == current_fiscal_year_end_date:
            if hasattr(self, '_validate_called'):
                return  
            self._validate_called = True  
            try:
                default_template = frappe.db.get_single_value("Target Settings", "annual_auto_repeat_template")
                sales_person_target_templates = frappe.db.get_list("Sales Person Target Template", filters={"enabled" : 1} ,fields=["*"])
                templates_with_regular_cat = [
                    record.name for record in sales_person_target_templates
                    if record.template_category == default_template
                ]
                employee_records = frappe.db.get_list("Employee", filters={"status": "Active"}, fields=["*"])
                sales_person_records = frappe.db.get_list("Sales Person", filters={"enabled": 1}, fields=["*"])
                
                matching_employees = [
                    employee.name for employee in employee_records
                    if employee.custom_target_template in templates_with_regular_cat
                ]
                matching_salesPersons = [
                    sales_person.name for sales_person in sales_person_records
                    if sales_person.employee in matching_employees
                ]
                for template in templates_with_regular_cat:
                    target_template = frappe.get_doc("Sales Person Target Template", template)
                    target_template.to_date = next_fiscal_year_end_date
                    frappe.db.set_value("Sales Person Target Template", target_template.name, "to_date", next_fiscal_year_end_date)
                    target_template.reload()
                    
                    for salesperson in matching_salesPersons:
                        salesPersonRecord = frappe.get_doc("Sales Person", salesperson)
                        existing_dates = [
                            (entry.get("date"), entry.get("to_date")) for entry in salesPersonRecord.get("custom_lead")
                        ]

                        if (next_fiscal_year_start_date, next_fiscal_year_end_date) not in existing_dates:
                            if (target_template.get("lead_allocation")): 
                                for data in target_template.get("lead_allocation"):
                                    salesPersonRecord.append("custom_lead", {
                                        "date": next_fiscal_year_start_date,
                                        "to": next_fiscal_year_end_date,
                                        "target_type": target_template.get("template_category"),
                                        "including_sundays": target_template.get("include_sundays"),
                                        "consider_holiday_list": target_template.get("consider_holiday_list"),
                                        "holiday_list": target_template.get("holiday_list"),
                                        "target": data.get("per_day_target")
                                    })
                            else:
                                pass
                            if (target_template.get("visit_allocation")):
                                for data in target_template.get("visit_allocation"):
                                    salesPersonRecord.append("custom_daily_visit_details", {
                                        "from": next_fiscal_year_start_date,
                                        "to": next_fiscal_year_end_date,
                                        "target_type": target_template.get("template_category"),
                                        "including_sundays": target_template.get("include_sundays"),
                                        "consider_holiday_list": target_template.get("consider_holiday_list"),
                                        "holiday_list": target_template.get("holiday_list"),
                                        "target": data.get("per_day_target")
                                    })
                            else:
                                pass
                            if target_template.get("item_group_distribution"):
                                for data in target_template.get("item_group_distribution"):
                                    salesPersonRecord.append("custom_daily_item_group_details", {
                                        "brand": data.get("brand"),
                                        "item_group": data.get("item_group"),
                                        "uom": data.get("uom"),
                                        "target": data.get("quantity_per_day"),
                                        "date": next_fiscal_year_start_date,
                                        "to_date": next_fiscal_year_end_date,
                                        "included_sundays": target_template.get("include_sundays"),
                                        "consider_holiday_list": target_template.get("consider_holiday_list"),
                                        "holiday_list": target_template.get("holiday_list"),
                                        "target_type": target_template.get("template_category")
                                    })
                            else:
                                pass
                            if target_template.get("item_distribution"):
                                for data in target_template.get("item_distribution"):
                                    salesPersonRecord.append("custom_daily_item_name_details", {
                                        "brand": data.get("brand"),
                                        "item_name": data.get("item_name"),
                                        "uom": data.get("uom"),
                                        "target": data.get("quantity"),
                                        "from_date": next_fiscal_year_start_date,
                                        "to_date": next_fiscal_year_end_date,
                                        "include_sundays": target_template.get("include_sundays"),
                                        "consider_holiday_list": target_template.get("consider_holiday_list"),
                                        "holiday_list": target_template.get("holiday_list"),
                                        "target_type": target_template.get("template_category")
                                    })
                            else:
                                pass
                        salesPersonRecord.save()
                self.title_showcase = self.title or f"{self.designation} {self.template_category} Template"
            finally:
                if hasattr(self, '_validate_called'):
                    del self._validate_called
        else:
            pass



    @frappe.whitelist()
    def get_holidays(self):
        holidays_list = []
        holiday_record = frappe.get_doc("Holiday List", self.holiday_list)

        for holiday in holiday_record.holidays:
            if self.include_sundays == 1:
                if not holiday.weekly_off == 1:
                    holidays_list.append(
                        datetime.strptime(str(holiday.holiday_date), "%Y-%m-%d").date()
                    )
            else:
                holidays_list.append(
                    datetime.strptime(str(holiday.holiday_date), "%Y-%m-%d").date()
                )
        return holidays_list

    @frappe.whitelist()
    def get_the_total_days_of_distribution(self):
        holidays_list = []
        if self.consider_holiday_list == 1:
            holidays_list = self.get_holidays()
        holidays_list_str = [holiday.strftime("%Y-%m-%d") for holiday in holidays_list]

        from_date = datetime.strptime(str(self.from_date), "%Y-%m-%d")
        to_date = datetime.strptime(str(self.to_date), "%Y-%m-%d")

        total_days_list = []
        current_date = from_date

        while current_date <= to_date:
            current_date_str = current_date.strftime("%Y-%m-%d")
            if current_date.weekday() == 6:
                if self.include_sundays == 1:
                    total_days_list.append(current_date_str)
            else:
                if current_date_str not in holidays_list_str:
                    total_days_list.append(current_date_str)
            current_date += timedelta(days=1)
        return total_days_list

    def get_fiscal_year_end_date(self):
        date_within_fiscal_year = datetime.now().date()
        fiscal_year_end_date = get_year_ending(date_within_fiscal_year)
        fiscal_year_start_date = get_year_start(date_within_fiscal_year)
        return {"fiscal_year_end_date" : fiscal_year_end_date, "fiscal_year_start_date" : fiscal_year_start_date}

    @frappe.whitelist()
    def get_fiscal_year(self):
        fiscal_year_end_date = self.get_fiscal_year_end_date().get("fiscal_year_end_date")
        current_date = datetime.now().date()
        self.from_date = current_date
        self.to_date = fiscal_year_end_date
        return {
            "year_end_date": fiscal_year_end_date,
            "year_start_date": current_date,
        }
    

@frappe.whitelist()
def update_to_date():
    default_template = frappe.db.get_single_value("Target Settings", "annual_auto_repeat_template")
    auto_repeat_template = frappe.db.get_single_value("Target Settings", "annual_auto_repeat_template")
    sales_person_target_templates = frappe.db.get_list("Sales Person Target Template", fields=["*"])
    templates_with_regular_cat = []
    for records in sales_person_target_templates:
        if records.template_category == default_template and records.template_category == auto_repeat_template:
            templates_with_regular_cat.append(records.name)
    for template in templates_with_regular_cat:
        target_template = frappe.get_doc("Sales Person Target Template", template)
        target_template.to_date = "15-11-2024"
        target_template.save()


