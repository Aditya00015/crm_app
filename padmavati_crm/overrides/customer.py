# padmavati_crm/padmavati_crm/overrides/customer.py

from erpnext.selling.doctype.customer.customer import Customer

class CustomCustomer(Customer):
    def autoname(self):
        # Custom logic for autonaming
        pass
