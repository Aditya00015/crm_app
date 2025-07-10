import frappe, requests
from frappe.contacts.doctype.address.address import Address
from padmavati_crm.controllers.olaCreds import olaCreds


class customAddress(Address):
    @frappe.whitelist()
    def getLatLng(self):
        result = {}
        entireAddress = f"{self.address_line1 or ''} + {self.address_line2 or ''} + {self.city or ''} + {self.state or ''} + {self.pincode or ''}"
        API_URL = f"{olaCreds().get('api_url')}/places/v1/geocode"
        Params = {
            "address": entireAddress,
            "api_key": olaCreds().get("api_key"),
        }
        apiResponse = requests.get(url=API_URL, params=Params).json()

        if apiResponse.get("status") == "FAILURE":
            frappe.throw(f"{apiResponse.get('error_message')}")
        else:
            data = apiResponse.get("geocodingResults")[0].get("geometry")
            self.custom_latitude = data.get("location", {}).get("lat", "")
            self.custom_longitude = data.get("location", {}).get("lng", "")
            self.save()
            frappe.db.commit()
            return result

    def after_insert(self):
        self.update_lead_route_allocation()

    def update_lead_route_allocation(self):
        linked_lead = next(
            (link.link_name for link in self.links if link.link_doctype == "Lead"), None
        )
        if not linked_lead:
            return

        lead_doc = frappe.get_doc("Lead", linked_lead)

        route_allocations = frappe.get_all(
            "Route Allocation",
            filters={"status": "Working"},
            fields=["name", "sales_person", "area"],
        )

        if not route_allocations:
            return

        address_info = ", ".join(
            filter(
                None,
                [
                    self.address_line1,
                    self.address_line2,
                    self.city,
                    self.state,
                    self.pincode,
                    self.country,
                ],
            )
        )

        for route in route_allocations:
            if (
                route["sales_person"] == lead_doc.custom_sales_person
                and route["area"] == lead_doc.territory
            ):
                # Get full Route Allocation doc
                route_doc = frappe.get_doc("Route Allocation", route["name"])

                # Append to Route Allocation
                route_doc.append(
                    "lead_list",
                    {
                        "lead": lead_doc.name,
                        "shop": lead_doc.company_name,
                        "address_id": self.name,
                        "latitude": self.custom_latitude,
                        "longitude": self.custom_longitude,
                        "address": address_info,
                    },
                )
                route_doc.save(ignore_permissions=True)

                # Fetch existing Route Log for today
                route_log_name = frappe.get_value(
                    "Route Log",
                    {
                        "route_allocation": route_doc.name,
                        "date": frappe.utils.nowdate(),
                        "sales_person": lead_doc.custom_sales_person,
                    },
                    "name",
                )

                if route_log_name:
                    route_log = frappe.get_doc("Route Log", route_log_name)
                    route_log.append(
                        "lead_list",
                        {
                            "lead": lead_doc.name,
                            "shop": lead_doc.company_name,
                            "address_id": self.name,
                            "latitude": self.custom_latitude,
                            "longitude": self.custom_longitude,
                            "address": address_info,
                        },
                    )
                    route_log.save(ignore_permissions=True)

                # Commit once per route allocation processed
                frappe.db.commit()


def autoFetchCoords(doc, method):
    entireAddress = " ".join(
        filter(
            None,
            [doc.address_line1, doc.address_line2, doc.city, doc.state, doc.pincode],
        )
    )

    API_URL = f"{olaCreds().get('api_url')}/places/v1/geocode"
    Params = {
        "address": entireAddress,
        "api_key": olaCreds().get("api_key"),
    }

    try:
        apiResponse = requests.get(url=API_URL, params=Params).json()

        if apiResponse.get("status") == "FAILURE":
            frappe.throw(f"{apiResponse.get('error_message')}")

        results = apiResponse.get("geocodingResults")
        if not results:
            frappe.throw("No geocoding results found for this address.")

        geometry = results[0].get("geometry", {})
        location = geometry.get("location", {})
        lat = location.get("lat")
        lng = location.get("lng")

        if lat and lng:
            doc.custom_latitude = lat
            doc.custom_longitude = lng
            doc.save()
            frappe.db.commit()
        else:
            frappe.throw("Latitude and Longitude not found in API response.")

    except Exception as e:
        frappe.log_error(f"Geo API Error: {str(e)}", "Address Coordinate Fetch Error")
        frappe.throw("There was an error fetching the coordinates.")
