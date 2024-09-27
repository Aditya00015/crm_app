# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from datetime import datetime, timedelta


class WeeksMaster(Document):
	@frappe.whitelist()
	def get_fiscal_year_weeks(self):
		first_day_of_the_week = frappe.get_system_settings("first_day_of_the_week")
		start_date = datetime.strptime(self.year_start_date, "%Y-%m-%d")
		end_date = datetime.strptime(self.year_end_date, "%Y-%m-%d")
		days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
		
		if first_day_of_the_week not in days_of_week:
			raise ValueError(f"Invalid start day of the week: {first_day_of_the_week}")
		start_day_index = days_of_week.index(first_day_of_the_week)
		while start_date.weekday() != start_day_index:
			start_date -= timedelta(days=1)
		weeks_list = []
		current_start = start_date
		while current_start <= end_date:
			current_end = current_start + timedelta(days=6)
			if current_end > end_date:
				current_end = end_date
			week_dates = [
				(current_start + timedelta(days=i)).strftime("%Y-%m-%d")
				for i in range((current_end - current_start).days + 1)
			]

			weeks_list.append(
				{
					"weekStart": week_dates[0],
					"weekEnd": week_dates[-1],
				}
			)
			current_start = current_end + timedelta(days=1)

		return weeks_list


