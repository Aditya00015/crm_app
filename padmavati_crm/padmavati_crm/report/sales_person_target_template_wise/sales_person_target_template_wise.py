# Copyright (c) 2025, Sanskar and contributors
# For license information, please see license.txt

import frappe

def execute(filters=None):
    columns = get_columns()  
    data = []  
    
    parent_row = {
        "indent": 0,  # Indentation for parent row
        "item_code": "Water",  # Example item code
        "warehouse": "Store",  # Example warehouse
    }
    
    # Child row data
    child_row = {
        "indent": 1,  # Indentation for child row (1 to indicate child under parent)
        "item_code": "Water Bottle",  # Example child item code
        "warehouse": "Store",  # Same warehouse as parent (can be different if needed)
    }
    
    # Add parent and child rows to the data
    data.append(parent_row)
    data.append(child_row)  # Adding child row to the data
    
    # Return the columns and the data
    return columns, data

def get_columns():
    # Define the columns for the report
    columns = [
        {
            "fieldname": "item_code",  # Field name for item code
            "label": ("Item"),  # Column label for item code
            "fieldtype": "Data",  # Field type for item code
            "width": 300,  # Column width
        },
        {
            "fieldname": "warehouse",  # Field name for warehouse
            "label": ("Warehouse"),  # Column label for warehouse
            "fieldtype": "Data",  # Field type for warehouse
            "width": 100,  # Column width
        },
    ]
    return columns
