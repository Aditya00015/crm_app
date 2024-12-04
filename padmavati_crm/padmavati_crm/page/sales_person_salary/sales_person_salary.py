import frappe
from frappe.utils import today
from datetime import datetime , timedelta
from silverblue_otp.utils.commonAPIs import logged_in_sales_person_details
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
    months = [calendar.month_name[x] for x in range(1, 13)] + ["Custom  "]
    return {"Current_Month": current_month, "Months": months}


# Fetch Days of Month
@frappe.whitelist()
def get_dates_of_month(month_name=current_month_name, year=current_year):
    month_number = datetime.strptime(month_name, "%B").month
    num_days = calendar.monthrange(int(year), month_number)[1]
    dates = [day for day in range(1, num_days + 1)]
    return dates

# Get the dates from the range 
@frappe.whitelist()
def get_dates_from_date_range(from_date, to_date):
    from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    to_date = datetime.strptime(to_date, "%Y-%m-%d").date()
    date_list = []
    current_date = from_date
    while current_date <= to_date:
        date_list.append(current_date)
        current_date += timedelta(days=1)
    return [date.strftime("%d") for date in date_list]

# Get the dates from the range
@frappe.whitelist()
def get_dates_from_date_rangeFormat(from_date, to_date):
    from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    to_date = datetime.strptime(to_date, "%Y-%m-%d").date()
    date_list = []
    current_date = from_date
    while current_date <= to_date:
        date_list.append(current_date)
        current_date += timedelta(days=1)
    return [date.strftime("%Y-%m-%d") for date in date_list]


# Fetch Sales Persons Details
@frappe.whitelist()
def fetchSalesPersonDetails(MonthName=current_month_name, Year=current_year, designation="All", salesPerson=logged_in_sales_person_details(frappe.session.user).get("sales_person"), limit=10, fromDate=None, toDate=None):
    final_data = []
    dates = Get_Dates_Of_Month(month_name=str(MonthName), year=int(Year))
    if designation == "All" and salesPerson != "All":
        sales_persons_records = frappe.get_list("Sales Person", filters={"name" : salesPerson}, fields=["name"], limit_page_length=limit)       
    elif designation == "All" and salesPerson == "All":
        sales_persons_records = frappe.get_list("Sales Person", fields=["name"], limit_page_length=limit)
    elif designation != "All" and salesPerson == "All":
        sales_persons_records = frappe.get_list(
            "Sales Person", filters={"custom_employee_designation": designation}, fields=["name"], limit_page_length=limit
        )
    elif designation != "All" and salesPerson != "All":
            sales_persons_records = frappe.get_list(
                "Sales Person", filters={"custom_employee_designation": designation, "name" : salesPerson}, fields=["name"], limit_page_length=limit
            )
    elif salesPerson == "All":
        sales_persons_records = frappe.get_list("Sales Person", fields=["name"], limit_page_length=limit)
    for data in sales_persons_records:
        sales_person_record = frappe.get_doc("Sales Person", data["name"])
        sales_person_data = {
            "EmployeeId": sales_person_record.get("employee"),
            "SalesPersonName": sales_person_record.get("name").capitalize(),
            "Designation": sales_person_record.get("custom_employee_designation"),
            "data": [],
        }
        if sales_person_record.get("employee"):
            employee_record = frappe.get_doc(
                "Employee", sales_person_record.get("employee")
            )
            if employee_record.get("holiday_list"):
                holiday_record = frappe.get_doc("Holiday List", employee_record.get("holiday_list"))
                holiday_dates = [dates.holiday_date for dates in holiday_record.get("holidays") if not dates.weekly_off]
                wo_dates = [dates.holiday_date for dates in holiday_record.get("holidays") if dates.weekly_off]
                sales_person_data['holidays'] = holiday_dates
                sales_person_data['wo_dates'] = wo_dates
            if employee_record.get("ctc"):
                sales_person_data["Per Day Salary"] = (employee_record.get("ctc") / 12) / len(dates)
                sales_person_data["DOJ"] = employee_record.get("date_of_joining")
        if sales_person_record.get("custom_daily_item_group_details"):
            if fromDate is not None and toDate is not None:
                for date in get_dates_from_date_rangeFormat(fromDate, toDate):
                    current_date = datetime.strptime(date, "%Y-%m-%d").date()
                    for targetRecord in sales_person_record.get("custom_daily_item_group_details"):
                        target_start_date = targetRecord.get("date")
                        target_end_date = targetRecord.get("to_date")
                        if target_start_date <= current_date <= target_end_date:
                            sales_person_data["data"].append(
                                    {
                                        "date": date,
                                        "targetAllocated": targetAllocatedData(date, sales_person_data["holidays"], sales_person_data["wo_dates"], targetRecord.get("included_sundays"), targetRecord.get("consider_holiday_list"), targetRecord.get("target")),
                                        "targetAcheived": boxCount(
                                            sales_person_record.get("name"),
                                            date,
                                            targetRecord.get("item_group"),
                                        ),
                                        "salary" : round((boxCount(
                                            sales_person_record.get("name"),
                                            date,
                                            targetRecord.get("item_group")) / targetRecord.get("target")) * sales_person_data["Per Day Salary"])
                                    }
                                )
            else:
                for date in dates:
                    current_date = datetime.strptime(date, "%Y-%m-%d").date()
                    for targetRecord in sales_person_record.get("custom_daily_item_group_details"):
                        target_start_date = targetRecord.get("date")
                        target_end_date = targetRecord.get("to_date")
                        if target_start_date <= current_date <= target_end_date:
                            sales_person_data["data"].append(
                                    {
                                        "date": date,
                                        "targetAllocated": targetAllocatedData(date, sales_person_data["holidays"], sales_person_data["wo_dates"], targetRecord.get("included_sundays"), targetRecord.get("consider_holiday_list"), targetRecord.get("target")),
                                        "targetAcheived": boxCount(
                                            sales_person_record.get("name"),
                                            date,
                                            targetRecord.get("item_group"),
                                        ),
                                        "salary" : round((boxCount(
                                            sales_person_record.get("name"),
                                            date,
                                            targetRecord.get("item_group")) / targetRecord.get("target")) * sales_person_data["Per Day Salary"])
                                    }
                                )
                        else:
                            sales_person_data["data"].append(
                                    {
                                        "date": date,
                                        "targetAllocated": 0,
                                        "targetAcheived": boxCount(
                                            sales_person_record.get("name"),
                                            date,
                                            targetRecord.get("item_group"),
                                        ),
                                        "salary" : 0
                                    }
                                )
        else:
            if fromDate is not None and toDate is not None:
                sales_person_data["data"] = [
                {"date": date, "targetAllocated": 0, "targetAcheived": 0, "salary" : 0} for date in get_dates_from_date_rangeFormat(fromDate, toDate)
                ]
            else:
                sales_person_data["data"] = [
                    {"date": date, "targetAllocated": 0, "targetAcheived": 0, "salary" : 0} for date in dates
                ]
        final_data.append(sales_person_data)
    sorted_records = sorted(final_data, key=lambda x: x["SalesPersonName"])
    return sorted_records

# Fetch Sales Person Based on Designation
@frappe.whitelist()
def getSalesPersonsDesignationFilter(designation="All"):
    if designation == "All":
        sales_persons_records = frappe.get_list("Sales Person", fields=["name"])
    else:
        sales_persons_records = frappe.get_list(
            "Sales Person",
            filters={"custom_employee_designation": designation},
            fields=["name"],
        )
    final_data = [salesPerson.get("name") for salesPerson in sales_persons_records]
    sorted_sales_persons_records = sorted(final_data)
    return sorted_sales_persons_records

# Get the dates of the Month(Helper function)
def Get_Dates_Of_Month(month_name, year):
    month_number = datetime.strptime(month_name, "%B").month
    num_days = calendar.monthrange(year, month_number)[1]
    dates = [f"{year}-{month_number:02d}-{day:02d}" for day in range(1, num_days + 1)]
    return dates

# Calculate Sales Order Boxes Count
def boxCount(salesPersonName, date, itemGroup):
    quantity = 0
    salesPersons = getSubSalesPersons(salesPersonName)
    sales_order_records = frappe.get_list(
        "Sales Order",
        filters={
            "custom_sales_person": ["in", salesPersons],
            "transaction_date": date,
            "docstatus": 1,
        },
        fields=["name"],
    )
    for orderData in sales_order_records:
        sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
        if sales_order_record:
            for orderItem in sales_order_record.get("items"):
                print(itemGroup)
                if itemGroup in getParentGroups(orderItem.get("item_group")):
                    quantity += orderItem.get("qty", 0)
    return quantity

# Fetch the Child Sales Person based on Parent Sales person name
def getSubSalesPersons(salesPerson):
    def fetch_sub_sales_persons(parent_sales_person):
        sub_sales_persons = frappe.get_list(
            "Sales Person", 
            filters={"parent_sales_person": parent_sales_person}, 
            fields=["name"]
        )
        sub_person_names = [person["name"] for person in sub_sales_persons]
        for sub_person in sub_sales_persons:
            sub_person_names.extend(fetch_sub_sales_persons(sub_person["name"]))
        return sub_person_names
    all_sub_sales_persons = [salesPerson] + fetch_sub_sales_persons(salesPerson)
    return sorted(all_sub_sales_persons)


# Get Parent Item Groups
def getParentGroups(itemGroup):
    itemGroupRecord = frappe.get_doc("Item Group", itemGroup)
    parentGroups = []
    while itemGroupRecord.parent_item_group:
        parentGroups.append(itemGroupRecord.parent_item_group)
        itemGroupRecord = frappe.get_doc("Item Group", itemGroupRecord.parent_item_group)
    return parentGroups

# Based on sundays and holidays give the target allocated data
def targetAllocatedData(date, holidayList, WOList, sundayBool, HolidayBool, target):
    Date = datetime.strptime(date, '%Y-%m-%d').date()
    if sundayBool and HolidayBool:
        if Date in holidayList:
            return "HO"
        else:
            return target
    elif sundayBool:
        if Date in WOList:
            return "WO"
        else:
            return target
    elif HolidayBool:
        if Date in WOList:
            return "WO"
        elif Date in holidayList:
            return "HO"
        else:
            return target
    else:
        if Date in WOList:
            return "WO"
        elif Date in holidayList:
            return "HO"
        else:
            return target

    
