# Copyright (c) 2024, sanskar technolab and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


# class AreaAllocation(Document):
#     import frappe
# from frappe.model.document import Document


class AreaAllocation(Document):
    # def after_insert(self):
    #     # Only create area allocation documents after insertion
    #     self.create_area_allocation_documents()

    # def before_save(self):
    #     # Add a custom check to identify if it's an update scenario
    #     if not self.is_new():
    #         self.flag_for_update = True
    #     else:
    #         self.flag_for_update = False

    # def on_update(self):
    #     # Only call this method when updating an existing document and if the flag indicates it is an update
    #     if self.flag_for_update:
    #         self.create_area_allocation_documents()

    def on_submit(self):

        if self.location_list:
            fieldname_doctype_map = {
                "country_zone": "Country Zone",
                "state": "States",
                "state_zone": "State Zone",
                "district": "Districts",
                "district_zone": "District Zone",
                "area": "Area",
                "area_zone": "Area Zone",
                "society": "Society",
                "sub_society": "Sub Society",
            }

            for row in self.location_list:
                if not row.fieldname or not row.location_id or not row.sales_person:
                    continue
                doctype = fieldname_doctype_map.get(row.fieldname)
                if doctype:
                    existing_doc = frappe.db.exists(
                        {
                            "doctype": doctype,
                            "name": row.location_id,
                        }
                    )

                    if existing_doc:
                        doc = frappe.get_doc(doctype, row.location_id)
                        if doc.sales_person != row.sales_person:
                            doc.sales_person = row.sales_person
                            doc.save()
                            frappe.msgprint(
                                f"Sales Person changed for {row.location_name}."
                            )
                        else:
                            frappe.throw(
                                "Sales Person is already assigned to this location."
                            )
                    else:
                        new_doc = frappe.get_doc(
                            {
                                "doctype": doctype,
                                "name": row.location_id,
                                "sales_person": row.sales_person,
                            }
                        )
                        new_doc.insert()
                        frappe.msgprint(
                            f"Sales Person assigned for new location: {row.location_name}."
                        )

                    sales_doctype = frappe.get_doc("Sales Person", row.sales_person)

                    if not sales_doctype.custom_location_list:
                        sales_doctype.custom_location_list = []

                    location_exists = any(
                        loc.location_name == row.location_name
                        and loc.location_type
                        == fieldname_doctype_map.get(row.fieldname)
                        for loc in sales_doctype.custom_location_list
                    )

                    if not location_exists:
                        sales_doctype.append(
                            "custom_location_list",
                            {
                                "location_name": row.location_name,
                                "location_type": fieldname_doctype_map.get(
                                    row.fieldname
                                ),
                            },
                        )

                    sales_doctype.save()

            self.create_area_allocation_documents()

    def create_area_allocation_documents(self):
        # Iterate through each child row in 'location_list'
        for child in self.location_list:
            if child.sales_person:
                country_to_use = (
                    child.location_id
                    if child.fieldname == "country_zone"
                    else self.country_zone
                )
                state_to_use = (
                    child.location_id if child.fieldname == "state" else self.state
                )
                state_zone_to_use = (
                    child.location_id
                    if child.fieldname == "state_zone"
                    else self.state_zone
                )
                district_to_use = (
                    child.location_id
                    if child.fieldname == "district"
                    else self.district
                )
                district_zone_to_use = (
                    child.location_id
                    if child.fieldname == "district_zone"
                    else self.district_zone
                )
                area_to_use = (
                    child.location_id if child.fieldname == "area" else self.area
                )
                area_zone_to_use = (
                    child.location_id
                    if child.fieldname == "area_zone"
                    else self.area_zone
                )
                society_to_use = (
                    child.location_id if child.fieldname == "society" else self.society
                )
                sub_society_to_use = (
                    child.location_id
                    if child.fieldname == "sub_society"
                    else self.sub_society
                )
                # Create a new Area Allocation document
                new_area_allocation = frappe.get_doc(
                    {
                        "doctype": "Area Allocation",
                        "sales_person": child.sales_person,
                        "country_zone": country_to_use,
                        "country": self.country,
                        "state": state_to_use,
                        "state_zone": state_zone_to_use,
                        "district": district_to_use,
                        "district_zone": district_zone_to_use,
                        "area": area_to_use,
                        "area_zone": area_zone_to_use,
                        "society": society_to_use,
                        "sub_society": sub_society_to_use,
                        "street": self.street,
                        # Add any additional fields needed for the new document
                    }
                )

                # Insert the new document
                try:
                    new_area_allocation.insert()
                    frappe.msgprint(
                        f"New Area Allocation document created for {child.sales_person}."
                    )
                except Exception as e:
                    frappe.log_error(
                        message=str(e),
                        title="Error Creating Area Allocation Document",
                    )
                    frappe.msgprint(
                        f"Error creating Area Allocation document: {str(e)}"
                    )

    @frappe.whitelist()
    def fetch_location_settings(self):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        allDoctypeList = []
        nonEmptyDoctypeList = []
        finalRecords = {}
        for doctypes in location_settings.country_code_logic_table:
            allDoctypeList.append(doctypes.doctype_list)
            if doctypes.select != "Empty":
                nonEmptyDoctypeList.append(doctypes.doctype_list)
        finalRecords.update(
            allDoctypes=allDoctypeList, nonEmptyDoctypeList=nonEmptyDoctypeList
        )
        return finalRecords

        return location_settings.country_code_logic_table

    @frappe.whitelist()
    def fetch_salesPerson(self):
        if frappe.session.user == "Administrator":
            self.sales_person = "Sales Team"
            self.designation = "Administrator"
            frappe.db.commit()
            return
        else:
            # Fetch the employee record associated with the current user
            employee_record = frappe.get_list(
                "Employee",
                filters={"user_id": frappe.session.user},
                fields=["name", "designation"],
            )

            if not employee_record:
                frappe.throw("Employee record not found for the current user")

            # Get the first employee record from the list
            employee = employee_record[0]

            # Fetch the Sales Person record associated with the employee
            salesPersonRecord = frappe.get_list(
                "Sales Person",
                filters={"employee": employee.get("name")},
                fields=["name"],
            )

            if not salesPersonRecord:
                frappe.throw("Sales Person record not found for the current employee")

            # Set the designation and sales person
            self.designation = employee.get("designation")
            self.sales_person = salesPersonRecord[0].get("name")

            frappe.db.commit()
            return salesPersonRecord

    @frappe.whitelist()
    def get_related_data(self, country_zone):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[1].select == "Empty":
            # Fetch the related data from the Country Zone Doctype
            state = frappe.get_doc("Country Zone", country_zone)

            # Ensure the 'states_list' child table is present
            if state and state.states_list:
                # Return the first row of the 'states_list' child table
                first_state = state.states_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def state_doc(self, state):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[2].select == "Empty":
            # Fetch the related data from the States Doctype
            state_doc = frappe.get_doc("States", state)

            # Ensure the 'state_zone_list' child table is present
            if state_doc and state_doc.state_zone_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = state_doc.state_zone_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def state_zone_doc(self, state_zone):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[3].select == "Empty":
            # Fetch the related data from the States Doctype
            state_zone_doc = frappe.get_doc("State Zone", state_zone)

            # Ensure the 'state_zone_list' child table is present
            if state_zone_doc and state_zone_doc.district_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = state_zone_doc.district_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def dist(self, district):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[4].select == "Empty":
            # Fetch the related data from the States Doctype
            state_zone_doc = frappe.get_doc("Districts", district)

            # Ensure the 'state_zone_list' child table is present
            if state_zone_doc and state_zone_doc.district_zone_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = state_zone_doc.district_zone_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def dist_zone(self, district_zone):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[5].select == "Empty":
            # Fetch the related data from the States Doctype
            district_zone = frappe.get_doc("District Zone", district_zone)

            # Ensure the 'state_zone_list' child table is present
            if district_zone and district_zone.area_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = district_zone.area_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def area_area(self, area):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[6].select == "Empty":
            # Fetch the related data from the States Doctype
            area = frappe.get_doc("Area", area)

            # Ensure the 'state_zone_list' child table is present
            if area and area.area_zone_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = area.area_zone_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def area_area_zone(self, area_zone):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[7].select == "Empty":
            # Fetch the related data from the States Doctype
            area_zone = frappe.get_doc("Area Zone", area_zone)

            # Ensure the 'state_zone_list' child table is present
            if area_zone and area_zone.society_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = area_zone.society_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def society_so(self, society):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[7].select == "Empty":
            # Fetch the related data from the States Doctype
            society = frappe.get_doc("Society", society)

            # Ensure the 'state_zone_list' child table is present
            if society and society.sub_society_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = society.sub_society_list[0]
                return first_state
            else:
                return {}

    @frappe.whitelist()
    def sub_society_so(self, sub_society):
        location_settings = frappe.get_doc("Country Code Logic", self.country)
        data = location_settings.country_code_logic_table
        if data[8].select == "Empty":
            # Fetch the related data from the States Doctype
            sub_society = frappe.get_doc("Sub Society", sub_society)

            # Ensure the 'state_zone_list' child table is present
            if sub_society and sub_society.street_list:
                # Return the first row of the 'state_zone_list' child table
                first_state = sub_society.street_list[0]
                return first_state
            else:
                return {}

    # @frappe.whitelist()
    # def state_doc(state):
    #     # Fetch the related data from the States Doctype
    #     state_doc = frappe.get_doc("States", state)

    #     # Initialize a list to hold state zones
    #     state_zones = []

    #     # Ensure the 'state_zone_list' child table is present
    #     if state and state_doc.state_zone_list:
    #         for row in state_doc.state_zone_list:
    #             # You can modify this to return specific fields you need
    #             state_zones.append(row.state_zone)  # Add the state_zone field to the list

    #     return state_zones  # Return the list of state zones


@frappe.whitelist()
def fetch_CountryZone(name):
    docdata = frappe.get_doc("Country", name)  # Get the current document
    child_table = docdata.custom_country_zone_list
    update_countyry = []
    for child in child_table:
        item_dict = {
            "zone_code": child.country_zone,
            "country_zone_name": child.country_zone_name,
            "country": "country_zone",
        }
        update_countyry.append(item_dict)

    return {"custom_country_zone_list": update_countyry}  # Returning the list


@frappe.whitelist()
def fetch_states(name, doctype, state):

    doc = frappe.get_doc("Country Code Logic", name)

    child_table = doc.country_code_logic_table

    if child_table[1].select == "Empty":
        return {}
    else:
        updated_states_list = []

        docdata = frappe.get_doc("Country Zone", doctype)
        for item in docdata.states_list:
            item_dict = {
                "state_name": item.state_name,  # Assuming 'name' is a field in StatesTable
                "state_id": item.state_id,  # Add other fields as necessary
                "state": state,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_states_list.append(item_dict)

        return {"states_list": updated_states_list}


@frappe.whitelist()
def fetch_state_zone(name, doctype, state_zone):
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    docdata = frappe.get_doc("States", doctype)  # Get the current document
    if child_table[2].select == "Empty":
        return {}
    else:
        updated_states_zone_list = []
        for item in docdata.state_zone_list:
            item_dict = {
                "state_zone_name": item.state_zone_name,  # Assuming 'name' is a field in StatesTable
                "state_zone_id": item.state_zone_id,  # Add other fields as necessary
                "state_zone": state_zone,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_states_zone_list.append(item_dict)
        return {"state_zone_list": updated_states_zone_list}  # Returning the list


@frappe.whitelist()
def fetch_district(name, doctype, district):
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    docdata = frappe.get_doc("State Zone", doctype)
    if child_table[3].select == "Empty":
        return {}
    else:
        updated_district_list = []
        for item in docdata.district_list:
            item_dict = {
                "district_name": item.district_name,  # Assuming 'name' is a field in StatesTable
                "district_id": item.district_id,  # Add other fields as necessary
                "district": district,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_district_list.append(item_dict)
        return {"district_list": updated_district_list}  # Returning the list


@frappe.whitelist()
def fetch_district_zone(name, doctype, district_zone):
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    docdata = frappe.get_doc("Districts", doctype)  # Get the current document
    if child_table[4].select == "Empty":
        return {}
    else:
        updated_district_zone_list = []
        for item in docdata.district_zone_list:
            item_dict = {
                "district_zone_name": item.district_zone_name,  # Assuming 'name' is a field in StatesTable
                "district_zone_id": item.district_zone_id,  # Add other fields as necessary
                "district_zone": district_zone,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_district_zone_list.append(item_dict)
        return {"district_zone_list": updated_district_zone_list}  # Returning the list


@frappe.whitelist()
def fetch_Area(name, doctype, area):
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    docdata = frappe.get_doc("District Zone", doctype)
    if child_table[5].select == "Empty":
        return {}  # Get the current document
    else:
        updated_area_list = []
        for item in docdata.area_list:
            item_dict = {
                "area_name": item.area_name,  # Assuming 'name' is a field in StatesTable
                "area_id": item.area_id,  # Add other fields as necessary
                "area": area,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_area_list.append(item_dict)
        return {"area_list": updated_area_list}  # Returning the list


@frappe.whitelist()
def fetch_AreaZone(name, doctype, area_zone):
    docdata = frappe.get_doc("Area", doctype)
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    if child_table[6].select == "Empty":
        return {}
    else:
        updated_area_zone_list = []
        for item in docdata.area_zone_list:
            item_dict = {
                "area_zone_name": item.area_zone_name,  # Assuming 'name' is a field in StatesTable
                "area_zone_id": item.area_zone_id,  # Add other fields as necessary
                "area_zone": area_zone,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_area_zone_list.append(item_dict)
        return {"area_zone_list": updated_area_zone_list}  # Returning the list


@frappe.whitelist()
def fetch_society(name, doctype, society):
    docdata = frappe.get_doc("Area Zone", doctype)
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    if child_table[7].select == "Empty":
        return {}
    else:
        updated_society_list = []
        for item in docdata.society_list:
            item_dict = {
                "society_name": item.society_name,  # Assuming 'name' is a field in StatesTable
                "society_id": item.society_id,  # Add other fields as necessary
                "society": society,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_society_list.append(item_dict)
        return {"society_list": updated_society_list}  # Returning the list


@frappe.whitelist()
def fetch_sub_society(name, doctype, sub_society):
    docdata = frappe.get_doc("Society", doctype)
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    if child_table[8].select == "Empty":
        return {}
    else:
        updated_sub_society_list = []
        for item in docdata.sub_society_list:
            item_dict = {
                "sub_society_name": item.sub_society_name,  # Assuming 'name' is a field in StatesTable
                "sub_society_code": item.sub_society_code,  # Add other fields as necessary
                "sub_society": sub_society,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_sub_society_list.append(item_dict)
        return {"sub_society_list": updated_sub_society_list}  # Returning the list


@frappe.whitelist()
def fetch_street(name, doctype, street):
    docdata = frappe.get_doc("Sub Society", doctype)
    doc = frappe.get_doc("Country Code Logic", name)
    child_table = doc.country_code_logic_table
    if child_table[9].select == "Empty":
        return {}
    else:
        updated_street_list = []
        for item in docdata.street_list:
            item_dict = {
                "street_name": item.street_name,  # Assuming 'name' is a field in StatesTable
                "street_code": item.street_code,  # Add other fields as necessary
                "street": street,  # Add the state value to the dictionary
            }  # Add the state value to each dictionary
            updated_street_list.append(item_dict)
        return {"street": updated_street_list}  # Returning the list
