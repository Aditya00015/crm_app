# Copyright (c) 2024, Sanskar and contributors
# For license information, please see license.txt

import frappe
import calendar
from frappe.utils import getdate
import datetime
import re
from bs4 import BeautifulSoup


def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    chart_labels = []
    total_target_allocated = []
    total_target_generated = []
    pattern = re.compile(r">(.*?)<")
    for columnLabels in data:
        chart_labels.append(columnLabels.get("sales_person_name"))
    unique_labels = []
    for label in chart_labels:
        if label not in unique_labels:
            unique_labels.append(label)
    for entry in data:
        total = 0
        month_leads_html = entry.get("month_leads_target")
        matches = pattern.search(month_leads_html)
        if matches:
            total = matches.group(1)
        if total == "0":
            total = 0
        else:
            total = int(total)
        total_target_allocated.append(total)
    for columnLabels in data:
        chart_labels.append(columnLabels.get("sales_person_name"))

    for entry in data:
        total = 0
        month_leads_html = entry.get("month_leads_generated")
        matches = pattern.search(month_leads_html)
        if matches:
            total = matches.group(1)
        if total == "0":
            total = 0
        else:
            total = int(total)
        total_target_generated.append(total)

    chart = {
        "data": {
            "labels": unique_labels,
            "datasets": [
                {
                    "name": "Lead Target",
                    "values": total_target_allocated,
                    "chartType": "bar",
                },
                {
                    "name": "Lead Acheived",
                    "values": total_target_generated,
                    "chartType": "bar",
                },
            ],
        },
        "height": 250,
        "type": "bar",
        "colors": ["#ffb97f", "#FF00FF"],
        "barOptions": {"spaceRatio": 0.9, "stacked": 1},
    }

    return columns, data, None, chart


def get_columns(filters):
    if not filters.get("month") or not filters.get("year"):
        filters["month"] = getdate().month
        filters["year"] = getdate().year
    else:
        filters["month"] = int(filters["month"])
        filters["year"] = int(filters["year"])

    columns = [
        {
            "label": "Employee name",
            "fieldname": "employee_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": "Sales Person",
            "fieldname": "sales_person_name",
            "fieldtype": "Link",
            "options": "Sales Person",
            "width": 150,
        },
        {
            "label": "Sales Person Designation",
            "fieldname": "sales_person_designation",
            "fieldtype": "Link",
            "options": "Designation",
            "width": 200,
        },
        {
            "label": "Lead Target Allocated",
            "fieldname": "month_leads_target",
            "fieldtype": "HTML",
            "width": 170,
        },
        {
            "label": "Lead Generated",
            "fieldname": "month_leads_generated",
            "fieldtype": "HTML",
            "width": 150,
        },
        {
            "label": "Sales Person Performance",
            "fieldname": "sales_person_performance",
            "fieldtype": "HTML",
            "width": 150,
        },
    ]

    return columns


def get_data(filters):
    sales_person_filters = {}
    if filters.get("sales_person"):
        sales_person_filters = {"name": filters.get("sales_person")}
    all_sales_persons_names_list = frappe.get_list(
        "Sales Person",
        filters=sales_person_filters,
        fields=["name", "employee", "custom_employee_designation"],
    )
    all_sales_persons_monthly_records = []
    for salesPerson in all_sales_persons_names_list:
        single_sales_person_record = frappe.get_doc(
            "Sales Person", salesPerson.get("name")
        ).get("custom_monthly_lead_details")
        lead_count = frappe.db.count(
            "Lead",
            filters={
                "custom_sales_person": salesPerson.get("name"),
                "creation": [
                    "between",
                    (
                        f"{filters['year']}-{filters['month']:02d}-01",
                        f"{filters['year']}-{filters['month']:02d}-{calendar.monthrange(filters['year'], filters['month'])[1]}",
                    ),
                ],
            },
        )
        if not single_sales_person_record:
            all_sales_persons_monthly_records.append(
                {
                    "Sales Person": salesPerson.get("name"),
                    "Employee Id": salesPerson.get("employee"),
                    "SalesPerson Employee Name": frappe.get_value(
                        "Employee", salesPerson.get("employee"), "employee_name"
                    ),
                    "SalesPerson Designation": salesPerson.get(
                        "custom_employee_designation"
                    ),
                    "Monthly_Records": "0",
                    "lead_generated": lead_count,
                }
            )
        else:
            record_found = False
            for monthlyRecord in single_sales_person_record:
                month_start = monthlyRecord.get("month_start")
                month_end = monthlyRecord.get("month_end")
                if isinstance(month_start, str):
                    month_start = datetime.datetime.strptime(month_start, "%Y-%m-%d")
                if isinstance(month_end, str):
                    month_end = datetime.datetime.strptime(month_end, "%Y-%m-%d")
                if (
                    month_start.month == filters.month
                    and month_end.month == filters.month
                    and month_start.year == filters.year
                    and month_end.year == filters.year
                ):
                    all_sales_persons_monthly_records.append(
                        {
                            "Sales Person": salesPerson.get("name"),
                            "Employee Id": salesPerson.get("employee"),
                            "SalesPerson Employee Name": frappe.get_value(
                                "Employee", salesPerson.get("employee"), "employee_name"
                            ),
                            "SalesPerson Designation": salesPerson.get(
                                "custom_employee_designation"
                            ),
                            "Monthly_Records": monthlyRecord.get("target"),
                            "lead_generated": lead_count,
                        }
                    )
                    record_found = True
                    break
            if not record_found:
                all_sales_persons_monthly_records.append(
                    {
                        "Sales Person": salesPerson.get("name"),
                        "Employee Id": salesPerson.get("employee"),
                        "SalesPerson Employee Name": frappe.get_value(
                            "Employee", salesPerson.get("employee"), "employee_name"
                        ),
                        "SalesPerson Designation": salesPerson.get(
                            "custom_employee_designation"
                        ),
                        "Monthly_Records": "0",
                        "lead_generated": lead_count,
                    }
                )
    data = []
    for record in all_sales_persons_monthly_records:
        row = {
            "employee_name": f"<a href = '/app/employee/{record.get('Employee Id')}'>{record.get('SalesPerson Employee Name')}</a>",
            "sales_person_name": record.get("Sales Person"),
            "sales_person_designation": record.get("SalesPerson Designation"),
            "month_leads_target": get_month_leads_display(
                record.get("Monthly_Records")
            ),
            "month_leads_generated": get_month_leads_display(
                record.get("lead_generated")
            ),
            "sales_person_performance": "",
            "performance_color": "",
        }
        data.append(row)
    performance_category = frappe.get_all("Performance Category", fields=["name"])
    performance_category_list = []
    for category_data in performance_category:
        category_doc = frappe.get_doc("Performance Category", category_data.get("name"))
        for cat_dat in category_doc.doctype_list:
            if cat_dat.get("doctype_name") == "Lead":
                percentage_completion = cat_dat.get("percentage_completion")
                if percentage_completion is not None:
                    performance_category_list.append(
                        {
                            "Category": category_data.get("name"),
                            "Percentage": percentage_completion,
                            "Color": category_doc.get("category_color"),
                        }
                    )

    def extract_number(html_text):
        soup = BeautifulSoup(html_text, "html.parser")
        text = soup.get_text()
        match = re.search(r"\d+", text)
        return int(match.group(0)) if match else None

    for entry in data:
        month_leads_target_str = entry["month_leads_target"]
        month_leads_generated_str = entry["month_leads_generated"]
        month_leads_target = extract_number(month_leads_target_str)
        month_leads_generated = extract_number(month_leads_generated_str)

        if month_leads_target is not None and month_leads_target > 0:
            achievement_percentage = (month_leads_generated / month_leads_target) * 100
            sorted_categories = sorted(performance_category_list, key=lambda x: x["Percentage"])
            entry["sales_person_performance"] = None

            for category in sorted_categories:
                if achievement_percentage >= category["Percentage"]:
                    entry["sales_person_performance"] = (
                        f"<span style='color: {category['Color']}; text-align: center;width: 100%;display: block;'>{category['Category']}</span>"
                    )
            if not entry["sales_person_performance"]:
                lowest_category = sorted_categories[0]
                entry["sales_person_performance"] = (
                    f"<span style='color: {lowest_category['Color']}; text-align: center;width: 100%;display: block;'>{lowest_category['Category']}</span>"
                )
        else:
            entry["sales_person_performance"] = (
                f"<span style='text-align: center;width: 100%;display: block;'>No Target</span>"
            )
    return data


def get_month_leads_display(monthly_records):
    if monthly_records == "0" or monthly_records == 0:
        return '<span style="color: red;text-align: center;width: 100%;display: block;">0</span>'
    else:
        return f'<span style="color: green;text-align: center;width: 100%;display: block;">{monthly_records}</span>'