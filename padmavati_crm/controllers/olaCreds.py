import frappe

# get the OLA endpoints
def olaCreds():
     olaSetingsEnabled = frappe.db.get_single_value("OLA Maps Settings", "enable")
     if olaSetingsEnabled:
          ola_api_url = frappe.db.get_single_value("OLA Maps Settings", "base_url") or None
          ola_api_key = frappe.get_doc("OLA Maps Settings").get_password("api_key") or None
          return {
               "api_url": ola_api_url,
               "api_key": ola_api_key
          }
     else:
          return "OLA Maps Settings isn`t enabled"