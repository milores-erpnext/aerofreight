import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def setup_warehouse_freeze():
	remove_old_stock_settings_customization()

def remove_old_stock_settings_customization():
	for fieldname in (
		"custom_company_stock_frozen",
		"custom_stock_frozen_companies",
		"custom_stock_frozen_warehouses",
		"custom_stock_frozen_company",
		"custom_stock_frozen_warehouse",
	):
		name = f"Stock Settings-{fieldname}"
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)

	# the child tables are removed after the fields that used them
	for doctype in ("Stock Freeze Company", "Stock Freeze Warehouse"):
		if frappe.db.exists("DocType", doctype):
			frappe.delete_doc("DocType", doctype, ignore_permissions=True, force=True)
            