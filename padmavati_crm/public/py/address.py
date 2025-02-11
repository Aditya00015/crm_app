import frappe, requests
from frappe.contacts.doctype.address.address import Address
from padmavati_crm.controllers.olaCreds import olaCreds


class customAddress(Address):
    @frappe.whitelist()
    def getLatLng(self):
        result = {}
        entireAddress = f"{self.address_line1 or ''} + {self.address_line2 or ''} + {self.city or ''} + {self.state or ''} + {self.pincode or ''}"
        API_URL = f"{olaCreds().get("api_url")}/places/v1/autocomplete"
        Params = {
            "input": entireAddress,
            "api_key": olaCreds().get("api_key"),
        }
        apiResponse = requests.get(url=API_URL, params=Params).json()

        if apiResponse.get("status") == "FAILURE":
            frappe.throw(f"{apiResponse.get('error_message')}")
        else:
            data = apiResponse.get("predictions")[0].get("geometry")
            self.custom_latitude = data.get("location", {}).get("lat", "")
            self.custom_longitude = data.get("location", {}).get("lng", "")
            self.save()
            frappe.db.commit()
            return result
