from hrms.hr.doctype.vehicle_log.vehicle_log import VehicleLog as ERPNextVehicleLog
import frappe


class CustomVehicleLog(ERPNextVehicleLog):
    def on_submit(self):
        # First call original method logic
        super().on_submit()

        # Then add your custom logic to update last_service_date
        if self.service_detail:
            # Assuming service_detail has a field 'service_date'
            # Get the latest service date from child table
            # latest_service_date = None
            # for row in self.service_detail:
            #     if row.service_date:
            #         if not latest_service_date or self.creation > latest_service_date:
            #             latest_service_date = self.creation

            # if latest_service_date:
            # Update the Vehicle doctype's last_service_date field
            frappe.db.set_value(
                "Vehicle", self.license_plate, "custom_last_service_date", self.creation
            )


@frappe.whitelist()
def get_document_records_for_vehicle(vehicle_name):
    records = frappe.db.sql(
        """
        SELECT 
            dr.name, 
            dr.creation, 
            dr.modified,
            dr.status,
            dr.documents_name,
            dr.documet_number,
            dr.issue_date,
            dr.expiry_date,
            dr.validity_period_months
        FROM `tabDocument Record` dr
        JOIN `tabDynamic Link` dl ON dl.parent = dr.name
        WHERE dl.link_doctype = 'Vehicle' AND dl.link_name = %s
        """,
        vehicle_name,
        as_dict=True,
    )

    for record in records:
        attachments = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "Document Record",
                "attached_to_name": record["name"],
            },
            fields=["file_name", "file_url"]
        )
        record["attachments"] = attachments

    return records
