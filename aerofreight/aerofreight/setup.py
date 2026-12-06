import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

MODULE = "aerofreight"  # your app's module name


def create_stock_freeze_custom_fields():
	create_child_doctypes()
	remove_old_single_fields()

	create_custom_fields(
		{
			"Stock Settings": [
				{
					"fieldname": "custom_company_stock_frozen",
					"fieldtype": "Check",
					"label": "Company/Warehouse Stock Frozen",
					"insert_after": "stock_auth_role",
					"default": "0",
					"depends_on": "eval:doc.stock_frozen_upto",
					"description": "Enable to freeze stock for specific companies and/or warehouses instead of globally",
				},
				{
					"fieldname": "custom_stock_frozen_companies",
					"fieldtype": "Table MultiSelect",
					"label": "Freeze Stock for Companies",
					"options": "Stock Freeze Company",
					"insert_after": "custom_company_stock_frozen",
					"depends_on": "eval:doc.stock_frozen_upto && doc.custom_company_stock_frozen",
					"mandatory_depends_on": "eval:doc.stock_frozen_upto && doc.custom_company_stock_frozen",
					"description": "Stock will be frozen only for these companies",
				},
				{
					"fieldname": "custom_stock_frozen_warehouses",
					"fieldtype": "Table MultiSelect",
					"label": "Freeze Stock for Warehouses",
					"options": "Stock Freeze Warehouse",
					"insert_after": "custom_stock_frozen_companies",
					"depends_on": "eval:doc.stock_frozen_upto && doc.custom_company_stock_frozen",
					"description": "Leave blank to freeze all warehouses of the selected companies. A group warehouse also covers its child warehouses.",
				},
			]
		},
		update=True,
	)


def create_child_doctypes():
	for name, fieldname, label, options in [
		("Stock Freeze Company", "company", "Company", "Company"),
		("Stock Freeze Warehouse", "warehouse", "Warehouse", "Warehouse"),
	]:
		if frappe.db.exists("DocType", name):
			continue

		frappe.get_doc(
			{
				"doctype": "DocType",
				"name": name,
				"module": MODULE,
				"custom": 1,
				"istable": 1,
				"editable_grid": 1,
				"fields": [
					{
						"fieldname": fieldname,
						"fieldtype": "Link",
						"label": label,
						"options": options,
						"in_list_view": 1,
						"reqd": 1,
					}
				],
			}
		).insert(ignore_permissions=True)


def remove_old_single_fields():
	# the earlier single-value Link fields are replaced by the multi-selects
	for fieldname in ("custom_stock_frozen_company", "custom_stock_frozen_warehouse"):
		name = f"Stock Settings-{fieldname}"
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, ignore_permissions=True)