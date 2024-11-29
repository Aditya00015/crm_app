import frappe
from frappe.utils import today
from datetime import datetime
import calendar

current_month_name = calendar.month_name[datetime.strptime(today(), "%Y-%m-%d").month]
current_year = datetime.strptime(today(), "%Y-%m-%d").year

# Get all the Sales Persons Designation
@frappe.whitelist()
def fetchAllSalesPersonsDesignation():
    records = frappe.get_list(
        "Designation", filters={"custom_is_salesperson": 1}, fields=["name"]
    )
    sorted_records = sorted(records, key=lambda x: x["name"])
    return sorted_records


# Fetch Sales Persons as per Designation
@frappe.whitelist()
def fetchSalesPersons(Designation=None):
    if Designation:
        sales_persons_records = frappe.get_list(
            "Sales Person",
            filters={"custom_employee_designation": Designation},
            fields=["name"],
        )
        sorted_sales_person_records = sorted(
            sales_persons_records, key=lambda x: x["name"]
        )
        return sorted_sales_person_records
    else:
        sales_persons_records = frappe.get_list("Sales Person", fields=["name"])
        sorted_sales_person_records = sorted(
            sales_persons_records, key=lambda x: x["name"]
        )
        return sorted_sales_person_records


# Fetch Months as well as get current Month
@frappe.whitelist()
def fetchMonths():
    current_month = calendar.month_name[datetime.strptime(today(), "%Y-%m-%d").month]
    months = [calendar.month_name[x] for x in range(1, 13)]
    return {"Current_Month": current_month, "Months": months}


# Fetch Days of Month
@frappe.whitelist()
def get_dates_of_month(month_name=current_month_name, year=current_year):
    month_number = datetime.strptime(month_name, "%B").month
    num_days = calendar.monthrange(int(year), month_number)[1]
    dates = [day for day in range(1, num_days + 1)]
    return dates


# Fetch Sales Persons Details
@frappe.whitelist()
def fetchSalesPersonDetails(MonthName=current_month_name, Year=current_year, designation="All"):
    final_data = []
    dates = Get_Dates_Of_Month(month_name=str(MonthName), year=int(Year))
    if designation == "All":
        sales_persons_records = frappe.get_list("Sales Person", fields=["name"])
    else:
        sales_persons_records = frappe.get_list(
            "Sales Person", filters={"custom_employee_designation": designation}, fields=["name"]
        )
    for data in sales_persons_records:
        sales_person_record = frappe.get_doc("Sales Person", data["name"])
        sales_person_data = {
            "EmployeeId": sales_person_record.get("employee"),
            "SalesPersonName": sales_person_record.get("name"),
            "Designation": sales_person_record.get("custom_employee_designation"),
            "data": [],
        }
        if sales_person_record.get("employee"):
            employee_record = frappe.get_doc(
                "Employee", sales_person_record.get("employee")
            )
            if employee_record.get("ctc"):
                sales_person_data["Per Day Salary"] = (employee_record.get("ctc") / 12) / len(dates)
                sales_person_data["DOJ"] = employee_record.get("date_of_joining")
        if sales_person_record.get("custom_daily_item_group_details"):
            for date in dates:
                current_date = datetime.strptime(date, "%Y-%m-%d").date()
                for targetRecord in sales_person_record.get("custom_daily_item_group_details"):
                    target_start_date = targetRecord.get("date")
                    target_end_date = targetRecord.get("to_date")
                    if target_start_date <= current_date <= target_end_date:
                        is_sunday = current_date.weekday() == 6  
                        if not targetRecord.get("included_sundays") and is_sunday:
                            sales_person_data["data"].append(
                                {
                                    "date": date,
                                    "targetAllocated": "WO",
                                    "targetAcheived": boxCount(
                                        sales_person_record.get("name"),
                                        date,
                                        targetRecord.get("item_group"),
                                    ),
                                }
                            )
                        elif not is_sunday:
                            sales_person_data["data"].append(
                                {
                                    "date": date,
                                    "targetAllocated": targetRecord.get("target"),
                                    "targetAcheived": boxCount(
                                        sales_person_record.get("name"),
                                        date,
                                        targetRecord.get("item_group"),
                                    ),
                                    "salary" : (boxCount(
                                        sales_person_record.get("name"),
                                        date,
                                        targetRecord.get("item_group")) / targetRecord.get("target")) * sales_person_data["Per Day Salary"]
                                }
                            )
                            break
                        else:
                            sales_person_data["data"].append(
                                {
                                    "date": date,
                                    "targetAllocated": targetRecord.get("target"),
                                    "targetAcheived": boxCount(
                                        sales_person_record.get("name"),
                                        date,
                                        targetRecord.get("item_group"),
                                    ),
                                    "salary": 0
                                }
                            )
        else:
            sales_person_data["data"] = [
                {"date": date, "targetAllocated": 0, "targetAcheived": 0} for date in dates
            ]
        final_data.append(sales_person_data)
    return final_data


# Get the dates of the Month(Helper function)
def Get_Dates_Of_Month(month_name, year):
    month_number = datetime.strptime(month_name, "%B").month
    num_days = calendar.monthrange(year, month_number)[1]
    dates = [f"{year}-{month_number:02d}-{day:02d}" for day in range(1, num_days + 1)]
    return dates


# Calculate Sales Order Boxes Count
def boxCount(salesPersonName, date, itemGroup):
    quantity = 0
    sales_order_records = frappe.get_list(
        "Sales Order",
        filters={
            "custom_sales_person": salesPersonName,
            "transaction_date": date,
            "docstatus": 1,
        },
        fields=["name"],
    )
    for orderData in sales_order_records:
        sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
        if sales_order_record:
            for orderdata in sales_order_record.get("items"):
                if orderdata.get("item_group") == itemGroup:
                    quantity += orderdata.get("qty")
    return quantity
