import frappe
from frappe.model.document import Document
from datetime import datetime, timedelta, date
from frappe.utils import get_year_ending, get_year_start


class SalesPersonTargetTemplate(Document):
    def validate(self):
        self.regular_record()
        if self.title:
            self.title_showcase = self.title
        else:
            self.title_showcase = f"{self.designation} {self.template_category} Template"
        
        
    # Check if there is a regular template made for same location 
    def regular_record(self):
        default_template = frappe.db.get_single_value("Target Settings", "default_template_category")
        filters = {
            "enabled": 1,
            "designation": self.designation,
            "template_category": default_template
        }
        if self.country:
            filters["country"] = self.country
        if self.state:
            filters["state"] = self.state
        if self.district:
            filters["district"] = self.district
        if self.area:
            filters["area"] = self.area
        target_template_records = frappe.db.get_list(
            "Sales Person Target Template",
            filters=filters,
            fields=["name"],
            or_filters=[["name", "!=", self.name]] if self.name else []  
        )
        if len(target_template_records) == 1 and self.enabled:
            frappe.throw("Only one regular template can be enabled for the given location. Disable the other templates.")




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
    current_year = datetime.now().strftime("%Y")
    next_year = str(int(current_year) + 1)
    current_fiscal_year_end_date = get_year_ending(current_year)
    next_fiscal_year_start_date = get_year_start(next_year)
    next_fiscal_year_end_date = get_year_ending(next_year)

    if datetime.now().date() == current_fiscal_year_end_date:
        default_template = frappe.db.get_single_value("Target Settings", "annual_auto_repeat_template")
        sales_person_target_templates = frappe.db.get_list(
            "Sales Person Target Template", filters={"enabled": 1}, fields=["*"]
        )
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
        matching_salespersons = [
            sales_person.name for sales_person in sales_person_records
            if sales_person.employee in matching_employees
        ]
        for template_name in templates_with_regular_cat:
            target_template = frappe.get_doc("Sales Person Target Template", template_name)
            frappe.db.set_value("Sales Person Target Template", target_template.name, "to_date", next_fiscal_year_end_date)
            target_template.reload()
            for salesperson_name in matching_salespersons:
                sales_person_record = frappe.get_doc("Sales Person", salesperson_name)
                
                existing_dates = [
                    (entry.get("date"), entry.get("to_date")) for entry in sales_person_record.get("custom_lead")
                ]
                if (next_fiscal_year_start_date, next_fiscal_year_end_date) not in existing_dates:
                    if target_template.get("lead_allocation"):
                        for data in target_template.get("lead_allocation"):
                            sales_person_record.append("custom_lead", {
                                "date": next_fiscal_year_start_date,
                                "to": next_fiscal_year_end_date,
                                "target_type": target_template.get("template_category"),
                                "including_sundays": target_template.get("include_sundays"),
                                "consider_holiday_list": target_template.get("consider_holiday_list"),
                                "holiday_list": target_template.get("holiday_list"),
                                "target": data.get("per_day_target")
                            })
                    
                    if target_template.get("visit_allocation"):
                        for data in target_template.get("visit_allocation"):
                            sales_person_record.append("custom_daily_visit_details", {
                                "from": next_fiscal_year_start_date,
                                "to": next_fiscal_year_end_date,
                                "target_type": target_template.get("template_category"),
                                "including_sundays": target_template.get("include_sundays"),
                                "consider_holiday_list": target_template.get("consider_holiday_list"),
                                "holiday_list": target_template.get("holiday_list"),
                                "target": data.get("per_day_target")
                            })
                    
                    if target_template.get("item_group_distribution"):
                        for data in target_template.get("item_group_distribution"):
                            sales_person_record.append("custom_daily_item_group_details", {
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
                    
                    if target_template.get("item_distribution"):
                        for data in target_template.get("item_distribution"):
                            sales_person_record.append("custom_daily_item_name_details", {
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
                
                sales_person_record.save()


@frappe.whitelist()
def new_regular_target():
    next_day_date = datetime.now().date() + timedelta(days=1)
    previous_day_date = next_day_date - timedelta(days=1)
    default_template = frappe.db.get_single_value("Target Settings", "default_template_category")
    sales_person_target_templates = frappe.db.get_list("Sales Person Target Template", fields=["*"], filters={"template_category":default_template})
    new_sales_person_target_templates = frappe.db.get_list("Sales Person Target Template", fields=["*"], filters={"template_category":default_template, "from_date" : next_day_date, "enabled" : 1})
    new_regular_target_records = [{"name" : data.name, "from_date" : data.from_date, "to_date" : data.to_date, "country" : data.country, "state" : data.state, "district" : data.district, "area" : data.area, "designation" : data.designation} for data in new_sales_person_target_templates]
    employee_records = frappe.db.get_list("Employee", fields=["name", "custom_target_template"])
    old_regular_target_records = []
    for target in new_regular_target_records:
        matching_old_records = []
        for data in sales_person_target_templates:
            if (
                data.country == target["country"] and
                data.designation == target["designation"] and
                (not data.state or data.state == target["state"]) and
                (not data.district or data.district == target["district"]) and
                (not data.area or data.area == target["area"]) and
                data.enabled == 0
            ):
                matching_old_records.append(data.name)
        if matching_old_records:
            old_regular_target_records.append({target["name"]: matching_old_records})
    for target in old_regular_target_records:
        for target_name, old_record_names in target.items(): 
            for employee in employee_records:
                if employee.custom_target_template in old_record_names:
                    empployee_record = frappe.get_doc("Employee", employee.name)
                    empployee_record.custom_target_template = target_name
                    empployee_record.save()
                    frappe.db.commit()
                    empployee_record.reload()
                    sales_person_records = frappe.db.get_list("Sales Person", filters={"employee" : employee.name}, fields = ["*"])
                    new_template_record_detail = frappe.get_doc("Sales Person Target Template", target_name)
                    if sales_person_records:
                        salesPersonDetailedRecord = frappe.get_doc("Sales Person", sales_person_records[0]["name"])
                        if salesPersonDetailedRecord.get("custom_lead"):
                            if new_template_record_detail.get("lead_allocation"):
                                last_entry = salesPersonDetailedRecord.get("custom_lead")[-1]
                                last_entry.to = previous_day_date
                                for data in new_template_record_detail.get("lead_allocation"):
                                    salesPersonDetailedRecord.append("custom_lead", {
                                        "date" : next_day_date,
                                        "to" : new_template_record_detail.get("to_date"),
                                        "target_type" : default_template,
                                        "including_sundays" : new_template_record_detail.get("include_sundays"),
                                        "consider_holiday_list" : new_template_record_detail.get("consider_holiday_list"),
                                        "holiday_list" : new_template_record_detail.get("holiday_list"),
                                        "target" :  data.get("per_day_target")
                                    })
                            else:
                                pass
                        else:
                            pass
                        if salesPersonDetailedRecord.get("custom_daily_visit_details"):
                            if new_template_record_detail.get("visit_allocation"):
                                last_entry = salesPersonDetailedRecord.get("custom_daily_visit_details")[-1]
                                last_entry.to = previous_day_date
                                for data in new_template_record_detail.get("visit_allocation"):
                                    salesPersonDetailedRecord.append("custom_daily_visit_details", {
                                        "from" : next_day_date,
                                        "to" : new_template_record_detail.get("to_date"),
                                        "target_type" : default_template,
                                        "including_sundays" : new_template_record_detail.get("include_sundays"),
                                        "consider_holiday_list" : new_template_record_detail.get("consider_holiday_list"),
                                        "holiday_list" : new_template_record_detail.get("holiday_list"),
                                        "target" :  data.get("per_day_target")
                                    })
                            else:
                                pass
                            salesPersonDetailedRecord.save()
                            frappe.db.commit()
                            salesPersonDetailedRecord.reload()
                        else:
                            pass
                        if salesPersonDetailedRecord.get("custom_daily_item_group_details"):
                            if new_template_record_detail.get("item_group_distribution"):
                                for distribution in new_template_record_detail.get("item_group_distribution"):
                                    matching_entries = [
                                        entry for entry in salesPersonDetailedRecord.get("custom_daily_item_group_details")
                                        if entry.item_group == distribution.item_group and entry.brand == distribution.brand
                                    ]                   
                                    if matching_entries:
                                        last_entry = matching_entries[-1]
                                        last_entry.to_date = previous_day_date
                                        for data in new_template_record_detail.get("item_group_distribution"):
                                            salesPersonDetailedRecord.append("custom_daily_item_group_details", {
                                                "brand" : data.brand,
                                                "item_group" : data.item_group,
                                                "uom" : data.uom,
                                                "date": next_day_date,
                                                "to_date": new_template_record_detail.get("to_date"),
                                                "target_type": default_template,
                                                "included_sundays": new_template_record_detail.get("include_sundays"),
                                                "consider_holiday_list": new_template_record_detail.get("consider_holiday_list"),
                                                "holiday_list": new_template_record_detail.get("holiday_list"),
                                                "target_type" : default_template,
                                                "target": data.get("quantity_per_day")
                                            })
                                    else:
                                        pass
                            else:
                                pass
                            salesPersonDetailedRecord.save()
                            frappe.db.commit()
                            salesPersonDetailedRecord.reload()
                        else:
                            pass
                        if salesPersonDetailedRecord.get("custom_daily_item_name_details"):
                            if new_template_record_detail.get("item_distribution"):
                                for distribution in new_template_record_detail.get("item_distribution"):
                                    matching_entries = [
                                        entry for entry in salesPersonDetailedRecord.get("custom_daily_item_name_details")
                                        if entry.item_name == distribution.item_name and entry.brand == distribution.brand
                                    ]                   
                                    if matching_entries:
                                        last_entry = matching_entries[-1]
                                        last_entry.to_date = previous_day_date
                                        for data in new_template_record_detail.get("item_distribution"):
                                            salesPersonDetailedRecord.append("custom_daily_item_name_details", {
                                                "brand" : data.brand,
                                                "item_name" : data.item_name,
                                                "uom" : data.uom,
                                                "from_date": next_day_date,
                                                "to_date": new_template_record_detail.get("to_date"),
                                                "target_type": default_template,
                                                "include_sundays": new_template_record_detail.get("include_sundays"),
                                                "consider_holiday_list": new_template_record_detail.get("consider_holiday_list"),
                                                "holiday_list": new_template_record_detail.get("holiday_list"),
                                                "target_type" : default_template,
                                                "target": data.get("quantity")
                                            })
                                    else:
                                        pass
                            else:
                                pass
                            salesPersonDetailedRecord.save()
                            frappe.db.commit()
                            salesPersonDetailedRecord.reload()
                        else:
                            pass
                    else:
                        pass
                else:
                    pass

