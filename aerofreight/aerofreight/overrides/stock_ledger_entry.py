from datetime import date

import frappe
from frappe import _
from frappe.utils import add_days, cint, formatdate, getdate
from frappe.utils.nestedset import get_descendants_of

from erpnext.stock.doctype.stock_ledger_entry.stock_ledger_entry import (
	StockFreezeError,
	StockLedgerEntry,
)


class CustomStockLedgerEntry(StockLedgerEntry):
	def check_stock_frozen_date(self):
		check_scoped_stock_frozen_date(self.posting_date, self.company, self.warehouse)


# def is_stock_freeze_applicable(stock_settings, company=None, warehouse=None):
# 	# checkbox off: global freeze, same as standard behaviour
# 	if not (stock_settings.get("stock_frozen_upto") and stock_settings.get("custom_company_stock_frozen")):
# 		return True

# 	freeze_company = stock_settings.get("custom_stock_frozen_company")
# 	freeze_warehouse = stock_settings.get("custom_stock_frozen_warehouse")

# 	if warehouse and not company:
# 		company = frappe.get_cached_value("Warehouse", warehouse, "company")

# 	if freeze_company and company != freeze_company:
# 		return False

# 	if freeze_warehouse:
# 		if not warehouse:
# 			return False
# 		if warehouse != freeze_warehouse and warehouse not in get_descendants_of(
# 			"Warehouse", freeze_warehouse
# 		):
# 			return False
# 	return True

def get_freeze_scope(stock_settings):
	companies = {d.company for d in stock_settings.get("custom_stock_frozen_companies") or [] if d.company}

	warehouses = set()
	for d in stock_settings.get("custom_stock_frozen_warehouses") or []:
		if d.warehouse:
			warehouses.add(d.warehouse)
			# a group warehouse also covers its children
			warehouses.update(get_descendants_of("Warehouse", d.warehouse))

	return companies, warehouses


def is_stock_freeze_applicable(stock_settings, company=None, warehouse=None):
	# scope is only available with a freeze date; otherwise global (standard behaviour)
	if not (stock_settings.get("stock_frozen_upto") and stock_settings.get("custom_company_stock_frozen")):
		return True

	freeze_companies, freeze_warehouses = get_freeze_scope(stock_settings)

	if warehouse and not company:
		company = frappe.get_cached_value("Warehouse", warehouse, "company")

	if freeze_companies and company not in freeze_companies:
		return False

	if freeze_warehouses and warehouse not in freeze_warehouses:
		return False

	return True


def check_scoped_stock_frozen_date(posting_date, company=None, warehouse=None):
	stock_settings = frappe.get_cached_doc("Stock Settings")

	if not is_stock_freeze_applicable(stock_settings, company, warehouse):
		return

	if stock_settings.stock_frozen_upto:
		if (
			getdate(posting_date) <= getdate(stock_settings.stock_frozen_upto)
			and stock_settings.stock_auth_role not in frappe.get_roles()
		):
			frappe.throw(
				_("Stock transactions before {0} are frozen").format(
					formatdate(stock_settings.stock_frozen_upto)
				),
				StockFreezeError,
			)

	stock_frozen_upto_days = cint(stock_settings.stock_frozen_upto_days)
	if stock_frozen_upto_days:
		older_than_x_days_ago = add_days(getdate(posting_date), stock_frozen_upto_days) <= date.today()
		if older_than_x_days_ago and stock_settings.stock_auth_role not in frappe.get_roles():
			frappe.throw(
				_("Not allowed to update stock transactions older than {0}").format(stock_frozen_upto_days),
				StockFreezeError,
			)

def validate_freeze_scope(doc, method=None):
	if not (doc.get("stock_frozen_upto") and doc.get("custom_company_stock_frozen")):
		doc.custom_company_stock_frozen = 0
		doc.set("custom_stock_frozen_companies", [])
		doc.set("custom_stock_frozen_warehouses", [])
		return

	companies = {d.company for d in doc.get("custom_stock_frozen_companies") or [] if d.company}

	if not companies:
		frappe.throw(_("Please select at least one Company for the stock freeze"))

	for d in doc.get("custom_stock_frozen_warehouses") or []:
		warehouse_company = frappe.get_cached_value("Warehouse", d.warehouse, "company")
		if warehouse_company not in companies:
			frappe.throw(
				_("Row {0}: Warehouse {1} does not belong to the selected Companies").format(
					d.idx, frappe.bold(d.warehouse)
				)
			)