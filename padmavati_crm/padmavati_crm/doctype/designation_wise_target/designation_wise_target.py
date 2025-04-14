# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from datetime import datetime , timedelta
from frappe.utils import get_year_ending
import calendar


class DesignationWiseTarget(Document):
	# Check if there is already a Enabled Record for specified Designation
	def validate(self):
		if self.enable:
			existing_record = self.get_existing_record()
			if existing_record:
				frappe.throw(f"There is already an enabled record for Designation '{self.designation}', disable it to create a new one!")
		else:
			pass

	# Get the existing Enabled Record for specified Designation
	def get_existing_record(self):
		return frappe.db.get_list("Designation Wise Target", {"designation": self.designation, "enable": 1, "name" : ["!=" ,self.name]})

	# After Insert Check Employee with Designation mentioned and Update their target
	def after_insert(self):
		self.checkEnabled()
  
	def checkEnabled(self):
		if self.enable:
			recordCreationDate = datetime.strptime(self.creation, "%Y-%m-%d %H:%M:%S.%f").date()
			current_year = datetime.now().strftime("%Y")
			current_year_end_date = get_year_ending(current_year) 
			employeeRecords = frappe.db.get_list("Employee", filters={"designation": self.designation}, fields=["name"])
			filtered_employess = []
			for employees in employeeRecords:
				employeeRecord = frappe.get_doc("Employee", employees.get("name"))
				if employeeRecord.get("custom_target_allocation"): 
					filtered_employess.append(employeeRecord.get("name"))
			for data in filtered_employess:
				employeeRecord = frappe.get_doc("Employee", data)
				previousTargetData = []
				for data in employeeRecord.get("custom_target_allocation"):
					previousTargetData.append({
						"from_date": data.get("from_date"),
						"to_date": data.get("to_date"),
						"total_working_days": data.get("total_working_days"),
						"per_day_lead_target": data.get("per_day_lead_target"),
						"per_day_re_visit_target": data.get("per_day_re_visit_target"),
						"per_day_order_target": data.get("per_day_order_target")
					})
				for newData in calculateDateRange(recordCreationDate, current_year_end_date, self.include_sundays, self.consider_holidays, self.per_day_lead_target, self.per_day_revisit_target, self.per_order_margin, employeeRecord.get("ctc"), employeeRecord.get("holiday_list")):
					previousTargetData.append(newData)
				cleaned_data = []
				for i, current_item in enumerate(previousTargetData):
					match_found = False
					for j, comparison_item in enumerate(previousTargetData):
						if i != j and current_item['from_date'] == comparison_item['from_date'] and current_item['to_date'] == comparison_item['to_date']:
							if 'type' not in current_item:
								match_found = True
								break
					if not match_found:
						cleaned_data.append(current_item)
				for i, item in enumerate(cleaned_data):
					for j, compare_item in enumerate(cleaned_data):
						if i == j:
							continue
						if compare_item['from_date'] <= item['from_date'] <= compare_item['to_date']:
							compare_item['to_date'] = item['from_date'] - timedelta(days=1)
							compare_item['total_working_days'] = compare_item['total_working_days'] - item['total_working_days']
				employeeRecord.set("custom_target_allocation", [])
				for NewData in cleaned_data:
					employeeRecord.set("custom_item_group_to_be_allocated", self.default_item_group)
					employeeRecord.set("custom_per_order_margin", self.per_order_margin)
					employeeRecord.append("custom_target_allocation", NewData)
				employeeRecord.save()
				frappe.db.commit()
				
 
def calculateDateRange(recordDate, current_year_end_date, include_sundays, considerHolidays,  LeadTarget, RevisitTarget, orderMargin, ctc, HolidayList):
	result = []
	if not include_sundays and not considerHolidays:
		while recordDate <= current_year_end_date:
			_, last_day = calendar.monthrange(recordDate.year, recordDate.month)
			end_of_month = datetime(recordDate.year, recordDate.month, last_day).date() 
			to_date = min(end_of_month, current_year_end_date)
			working_days = sum(1 for day in range((to_date - recordDate.replace(day=1)).days + 1)
							if (recordDate + timedelta(days=day)).weekday() != 6)
			result.append({
				"from_date": recordDate,
				"to_date": to_date,
				"total_working_days": working_days,
				"per_day_lead_target": LeadTarget,
				"per_day_re_visit_target": RevisitTarget,
				"per_day_order_target": round((((ctc / 12) / ((to_date - recordDate.replace(day=1)).days + 1))) / orderMargin),
    			"type": "Updated"
			})
			recordDate = to_date + timedelta(days=1)
	elif considerHolidays and include_sundays:
		Employee_holiday_list = frappe.get_doc("Holiday List", HolidayList)
		holiday_dates = set()
		sunday_dates = set()
		for data in Employee_holiday_list.get("holidays"):
			holiday_date = (data.get("holiday_date"))
			if data.get("weekly_off"):
				sunday_dates.add(holiday_date)
			else:
				holiday_dates.add(holiday_date)
		while recordDate <= current_year_end_date:
			_, last_day = calendar.monthrange(recordDate.year, recordDate.month)
			end_of_month = datetime(recordDate.year, recordDate.month, last_day).date()
			to_date = min(end_of_month, current_year_end_date)
			working_days = sum(
				1 for day in range((to_date - recordDate.replace(day=1)).days + 1)
				if (
					(current_date := recordDate + timedelta(days=day)).weekday() == 6 or
					current_date not in holiday_dates
				)
			)
			result.append({
				"from_date": recordDate,
				"to_date": to_date,
				"total_working_days": working_days,
				"per_day_lead_target": LeadTarget,
				"per_day_re_visit_target": RevisitTarget,
				"per_day_order_target": round((((ctc / 12) / ((to_date - recordDate.replace(day=1)).days + 1))) / orderMargin),
				"type": "Updated"
			})
			recordDate = to_date + timedelta(days=1)
	elif considerHolidays and not include_sundays:
		Employee_holiday_list = frappe.get_doc("Holiday List", HolidayList)
		holiday_dates = set() 
		sunday_dates = set()
		for data in Employee_holiday_list.get("holidays"):
			holiday_date = data.get("holiday_date")
			if data.get("weekly_off"):
				sunday_dates.add(holiday_date)
			else:
				holiday_dates.add(holiday_date)
		while recordDate <= current_year_end_date:
			_, last_day = calendar.monthrange(recordDate.year, recordDate.month)
			end_of_month = datetime(recordDate.year, recordDate.month, last_day).date()
			to_date = min(end_of_month, current_year_end_date)
			working_days = sum(
				1 for day in range((to_date - recordDate.replace(day=1)).days + 1)
				if (
					(current_date := recordDate + timedelta(days=day)).weekday() != 6 and
					current_date not in holiday_dates
				)
			)
			result.append({
				"from_date": recordDate,
				"to_date": to_date,
				"total_working_days": working_days,
				"per_day_lead_target": LeadTarget,
				"per_day_re_visit_target": RevisitTarget,
				"per_day_order_target": round((((ctc / 12) / ((to_date - recordDate.replace(day=1)).days + 1))) / orderMargin),
				"type": "Updated"
			})
			recordDate = to_date + timedelta(days=1)
	else:
		while recordDate <= current_year_end_date:
			_, last_day = calendar.monthrange(recordDate.year, recordDate.month)
			end_of_month = datetime(recordDate.year, recordDate.month, last_day).date()
			to_date = min(end_of_month, current_year_end_date)
			total_days = (to_date - recordDate.replace(day=1)).days + 1
			result.append({
				"from_date": recordDate,
				"to_date": to_date,
				"total_working_days": total_days,
				"per_day_lead_target": LeadTarget,
				"per_day_re_visit_target": RevisitTarget,
				"per_day_order_target": round((((ctc / 12) / ((to_date - recordDate.replace(day=1)).days + 1))) / orderMargin),
				"type": "Updated"
			})
			recordDate = to_date + timedelta(days=1)
	return result


def appendDataInChildTable(newTargetData):
    structuredTargetData = []
    for data in newTargetData:
        structuredTargetData.append({
            "from_date": data.get("from_date"),
            "to_date": data.get("to_date"),
            "total_working_days": data.get("total_working_days"),
            "per_day_lead_target": data.get("per_day_lead_target"),
            "per_day_re_visit_target": data.get("per_day_re_visit_target"),
            "per_day_order_target": data.get("per_day_order_target")
        })
    return structuredTargetData
        