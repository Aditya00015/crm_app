import frappe
from frappe.model.document import Document
from frappe import _

# class customEvent(Document):
class customEvent(Document):
    def validate(self):
        if self.owner=="Administrator":
            self.custom_sales_person = "Sales Team"
        else:
            employee_name = frappe.get_list("Employee", filters={"user_id" : self.owner}, fields=["*"])
            sales_person_name = frappe.get_list("Sales Person", filters={"employee" : employee_name[0].get("name")}, fields=["*"])
            self.custom_sales_person = sales_person_name[0].get("name")

# class customEvent(Document):
#     def validate(self):
#         if self.owner=="Administrator":
#             self.custom_sales_person = "Sales Team"
#         else:
#             employee_name = frappe.get_list("Employee", filters={"user_id" : self.owner}, fields=["*"])
#             sales_person_name = frappe.get_list("Sales Person", filters={"employee" : employee_name[0].get("name")}, fields=["*"])
#             self.custom_sales_person = sales_person_name[0].get("name")
                