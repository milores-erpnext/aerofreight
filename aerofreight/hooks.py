app_name = "aerofreight"
app_title = "Aerofreight"
app_publisher = "Milores"
app_description = "Aerofreight"
app_email = "erpnextadmin@milores.net"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "aerofreight",
# 		"logo": "/assets/aerofreight/logo.png",
# 		"title": "Aerofreight",
# 		"route": "/aerofreight",
# 		"has_permission": "aerofreight.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/aerofreight/css/aerofreight.css"
# app_include_js = "/assets/aerofreight/js/aerofreight.js"
app_include_js = "/assets/aerofreight/js/customer_ledger_summary.js"

# include js, css files in header of web template
# web_include_css = "/assets/aerofreight/css/aerofreight.css"
# web_include_js = "/assets/aerofreight/js/aerofreight.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "aerofreight/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
    "Asset" : "public/js/asset.js",
    "Opportunity" : "public/js/opportunity.js",
    "Sales Invoice" : "public/js/sales_invoice.js",
    "Landed Cost Voucher" : "public/js/landed_cost_voucher.js",
    "Purchase Invoice" : "public/js/purchase_invoice.js",
    "Sales Order" : "public/js/sales_order.js",
    "Purchase Receipt" : "public/js/purchase_receipt.js"
    }
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
doctype_list_js = {
    "Sales Invoice" : "public/js/sales_invoice_list.js",
    "Purchase Invoice" : "public/js/purchase_invoice_list.js"
    }
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "aerofreight/public/icons.svg"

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

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "aerofreight.utils.jinja_methods",
# 	"filters": "aerofreight.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "aerofreight.install.before_install"
# after_install = "aerofreight.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "aerofreight.uninstall.before_uninstall"
# after_uninstall = "aerofreight.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "aerofreight.utils.before_app_install"
# after_app_install = "aerofreight.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "aerofreight.utils.before_app_uninstall"
# after_app_uninstall = "aerofreight.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "aerofreight.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "aerofreight.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }


permission_query_conditions = {
    "Password Manager": "aerofreight.aerofreight.doctype.password_manager.password_manager.get_permission_query_conditions"
}

has_permission = {
    "Password Manager": "aerofreight.aerofreight.doctype.password_manager.password_manager.has_permission"
}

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


add_to_apps_screen = [
    {
        "name": "password",
        "title": "Password Management",
        "route": "/app/password-manager",
    }
]

# doc_events = {
#     "Customer": {
#         "validate": "aerofreight.aerofreight.overrides.customer.validate"
#     }
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"aerofreight.tasks.all"
# 	],
# 	"daily": [
# 		"aerofreight.tasks.daily"
# 	],
# 	"hourly": [
# 		"aerofreight.tasks.hourly"
# 	],
# 	"weekly": [
# 		"aerofreight.tasks.weekly"
# 	],
# 	"monthly": [
# 		"aerofreight.tasks.monthly"
# 	],
# }

scheduler_events = {
    "cron": {
        "0 0 * * *": [
            "aerofreight.aerofreight.api.disable_expired_customers"
        ]
    },
    "daily": [
        "aerofreight.tasks.kyc_expiry.send_kyc_expiry_assignments"
    ],
    "daily_maintenance": [
        "aerofreight.aerofreight.api.run_depreciation",
    ]
}

# Testing
# -------

# before_tests = "aerofreight.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "aerofreight.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "aerofreight.event.get_events"
# }
override_whitelisted_methods = {
	"frappe.desk.form.assign_to.add": "aerofreight.aerofreight.api.add",
    "cheque_management.cheque_management.doc_event.payment_entry.custom_cancel_payment_entry": "aerofreight.aerofreight.api.custom_aero_cancel_payment_entry"
}

override_doctype_class = {
    "Report": "aerofreight.aerofreight.overrides.report.CustomReport",
    "Landed Cost Voucher":"aerofreight.aerofreight.overrides.landed_cost_voucher.CustomLandedCostVoucher",
    "Stock Ledger Entry": "aerofreight.aerofreight.overrides.stock_ledger_entry.CustomStockLedgerEntry"
}

#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "aerofreight.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["aerofreight.utils.before_request"]
# after_request = ["aerofreight.utils.after_request"]

# Job Events
# ----------
# before_job = ["aerofreight.utils.before_job"]
# after_job = ["aerofreight.utils.after_job"]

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

fixtures = [
    {
        "dt": "Client Script",
        "filters": [["module", "=", "Aerofreight"]]
    },
     {
        "dt": "Property Setter",
        "filters": [
            ["name", "=", "Sales Order Item-valuation_rate-permlevel"]
        ]
    }
]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"aerofreight.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

after_migrate = ["aerofreight.aerofreight.setup.setup_warehouse_freeze"]
