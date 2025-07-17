import frappe
from frappe import _


@frappe.whitelist(allow_guest=True)
def get_customer():
    data = frappe.get_list("Customer", fields=["*"])
    return data

@frappe.whitelist(allow_guest=True)
def salesPersonLocationTracking(id, lat, lng, centerLat, centerLng):
    if id and lat and lng and centerLat and centerLng:
        salesPerson = frappe.db.get_value(
            "Sales Person",
            {"employee": frappe.db.get_value("Employee", {"user_id": id}, "name")},
            "name",
        )
        if salesPerson:
            doc = frappe.new_doc("Sales Location Mapping")
            doc.sales_person = salesPerson
            doc.latitude = lat
            doc.longitude = lng
            doc.center_latitude = centerLat
            doc.center_longitude = centerLng
            doc.save()
            frappe.db.commit()
            return {"status": "success", "message": _("Location updated successfully.")}
        else:
            return {
                "status": "error",
                "message": _("Sales Person not found for the given user ID."),
            }
    else:
        return {"status": "error", "message": _("Invalid parameters provided.")}
