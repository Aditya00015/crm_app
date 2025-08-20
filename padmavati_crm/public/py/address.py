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
