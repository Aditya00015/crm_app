import frappe
from frappe.model.document import Document
from datetime import datetime, timedelta
from frappe.utils import get_year_ending, get_year_start


class SalesPersonTargetTemplate(Document):
    def validate(self):
        if self.title:
            self.title_showcase = self.title
        else:
            self.title_showcase = (
                f"{self.designation} {self.template_category} Template"
            )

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
        fiscal_year_start_date = self.get_fiscal_year_end_date().get("fiscal_year_start_date")
        self.from_date = fiscal_year_start_date
        self.to_date = fiscal_year_end_date
        return {
            "year_end_date": fiscal_year_end_date,
            "year_start_date": fiscal_year_start_date,
        }
