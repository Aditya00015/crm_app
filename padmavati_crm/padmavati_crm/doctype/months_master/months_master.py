# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from datetime import datetime, timedelta
from frappe.utils import get_first_day, get_last_day, add_months


class MonthsMaster(Document):
    @frappe.whitelist()
    def get_dates(self):
        month_mapping = {
            "January": 10,
            "February": 11,
            "March": 12,
            "April": 1,
            "May": 2,
            "June": 3,
            "July": 4,
            "August": 5,
            "September": 6,
            "October": 7,
            "November": 8,
            "December": 9,
        }

        first_day_of_the_week = frappe.get_system_settings("first_day_of_the_week")
        month_name = self.month
        month = month_mapping.get(month_name)
        if month is None:
            frappe.throw("Invalid month name: {}".format(month_name))
        fiscal_year_start_date = self.year_start_date
        current_date = add_months(fiscal_year_start_date, month - 1)
        month_start_date = get_first_day(current_date)
        month_end_date = get_last_day(current_date)
        date_count = (month_end_date - month_start_date).days + 1
        self.month_start = month_start_date
        self.month_end = month_end_date
        self.total_days = date_count
