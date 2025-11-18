app_name = "padmavati_crm"
app_title = "Padmavati_CRM"
app_publisher = "Sanskar"
app_description = "CRM"
app_email = "Srushti@sanskartechnolab.com"
app_license = "mit"

import frappe.model.document
from padmavati_crm.overrides.document import check_if_latest
frappe.model.document.Document.check_if_latest = check_if_latest

from padmavati_crm.public.py.overide import CustomItemGSTDetails
from india_compliance.gst_india.overrides.transaction import ItemGSTDetails
ItemGSTDetails = CustomItemGSTDetails
# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
    {
        "name": "crm",
        "logo": "/assets/padmavati_crm/images/CRM.png",
        "title": "CRM",
        "route": "/app/crm",
    }
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "public/css/targetTemplatePreview.css"
# app_include_js = "/assets/padmavati_crm/js/module_dashboard.js"

# include js, css files in header of web template
# web_include_css = "/assets/padmavati_crm/css/padmavati_crm.css"
# web_include_js = "/assets/padmavati_crm/js/padmavati_crm.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "padmavati_crm/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views

doctype_js = {
    "Lead": "public/js/lead.js",
    "Holiday List": "public/js/holiday_list.js",
    "Sales Person": "public/js/sales_person.js",
    "Customer": "public/js/customer.js",
    "Customer Group": "public/js/customerGroup.js",
    "Employee": "public/js/employee.js",
    "Sales Invoice": "public/js/sales_invoice.js",
    "Address": "public/js/address.js",
    "Delivery Note": "public/js/delivery_note.js",
    "Opportunity":"public/js/opportunity.js",
    "Loyalty Program":"public/js/loyalty_program.js",
    "LMS Quiz":"public/js/lms_quiz.js",
    "Item Tax Template":"public/js/item_tax_template.js",
    # "Vehicle":"public/js/vehicle.js"
    
}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "padmavati_crm/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "padmavati_crm.utils.jinja_methods",
# 	"filters": "padmavati_crm.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "padmavati_crm.install.before_install"
# after_install = "padmavati_crm.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "padmavati_crm.uninstall.before_uninstall"
# after_uninstall = "padmavati_crm.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "padmavati_crm.utils.before_app_install"
# after_app_install = "padmavati_crm.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "padmavati_crm.utils.before_app_uninstall"
# after_app_uninstall = "padmavati_crm.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "padmavati_crm.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways
# override_taxes_and_totals = "padmavati_crm.overrides.tax.CustomTaxesAndTotals"

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
    "Lead": "padmavati_crm.public.py.lead.CustomLead",
    # "Event": "padmavati_crm.public.py.event.customEvent",
    "Customer": "padmavati_crm.overrides.customer.CustomCustomer",
    "Employee": "padmavati_crm.public.py.employee.CustomEmployee",
    "Address": "padmavati_crm.public.py.address.customAddress",
    # "Sales Order": "padmavati_crm.public.py.salesorder.CustomSalesOrder",
    "Loyalty Program":"padmavati_crm.public.py.loyalty_program.customLoyaltyProgram",
    # "Vehicle Log": "padmavati_crm.public.py.vehicle_log.CustomVehicleLog",
    # "Vehicle": "padmavati_crm.public.py.vehicle.CustomVehicle",
    # "Delivery Note": "padmavati_crm.public.py.delivery_note.CustomDeliveryNote",
   
}

# override_whitelisted_methods = {
    
# }
# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

doc_events = {
    "Sales Person": {
        "after_insert": "padmavati_crm.public.py.salesPerson.SalesPerson_enqueue"
    },
    # "Sales Order": {
    #     "validate": "padmavati_crm.public.py.salesorder.validate_sales_order",
    # },
    "Address": {
        "after_insert": "padmavati_crm.public.py.address.autoFetchCoords",
    },
    #  "Sales Order": {
    # "validate": "padmavati_crm.public.py.salesorder.apply_custom_cess"
    # },
    #    "*": {
    #     "validate": "padmavati_crm.public.py.vehicle_log.create_document_records_generic",
    # },
     "Customer": {
        "after_insert": "padmavati_crm.public.py.loyalty_program.assign_loyalty_to_new_customer"
    }
}


# Scheduled Tasks
# ---------------

scheduler_events = {
    "monthly_template_target_update": {
        "00 23 * * *": ["padmavati_crm.public.py.salesPerson.updateTarget"]
    },
    "daily": [
        "padmavati_crm.public.py.loyalty_program.loyalty_program_month_end_rollover"
    ],
  
    "cron": {
         "* * * * *": [
            "padmavati_crm.padmavati_crm.doctype.material_refill.material_refill.send_material_refill_notifications"
        ],
        # ✅ Update Sales Incentives daily at 11 PM
        "0 23 * * *": [
            "padmavati_crm.padmavati_crm.doctype.sales_incentive.sales_incentive.update_daily_achieved"
        ],
        # ✅ Monthly target update (your existing one, renamed properly into cron)
        "0 23 * * *": [
            "padmavati_crm.public.py.salesPerson.updateTarget"
        ],
        # Example if you want 1st day of every month at 1 AM
        "0 1 1 * *": [
            "padmavati_crm.padmavati_crm.doctype.incentive_setup.incentive_setup.generate_incentives"
        ]
    },
}

# Testing
# -------

# before_tests = "padmavati_crm.install.before_tests"

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
    "erpnext.crm.doctype.lead.lead.make_customer": "padmavati_crm.public.py.lead.make_customer",
    
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "padmavati_crm.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["padmavati_crm.utils.before_request"]
# after_request = ["padmavati_crm.utils.after_request"]

# Job Events
# ----------
# before_job = ["padmavati_crm.utils.before_job"]
# after_job = ["padmavati_crm.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"padmavati_crm.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }


fixtures = [
    # {"dt": "Custom Field", "filters": [["module", "=", "Padmavati_CRM"]]},
    {
        "dt": "Workspace",
        "filters": [["title", "in", ["Target","CRM"]]],
    },
    # {
    #     "dt": "Property Setter",
    #     "filters": [["module", "=", "Padmavati_CRM"]],
    # },
    # {
    #     "dt": "Print Format",
    #     "filters": [["module", "=", "Padmavati_CRM"]],
    # },
    {
        "dt": "Letter Head",
        "filters": [["name", "in", ["Commom Header"]]],
     },
    # {
    #     "dt": "Role",
    #     "filters": [
    #         [
    #             "role_name",
    #             "in",
    #             ["Cash Collection Manager", "Cash Collection User", "Survey User","Fleet User","Fleet Manager","KYC User","KYC Verifier"],
    #         ]
    #     ],
    # },
    # {
    #     "dt": "Custom DocPerm",
    #     "filters": [
    #         [
    #             "role",
    #             "in",
    #             ["Cash Collection Manager", "Cash Collection User", "Survey User","Fleet User","Fleet Manager","KYC User","KYC Verifier"],
    #         ]
    #     ],
    # },
    {
        "dt": "Workflow",
        "filters": [["workflow_name", "in", ["Reward Product Order Approval"]]]
    },
    {
        "dt": "Workflow Action Master",
    },
    {
        "dt": "Workflow State",
    },
]
