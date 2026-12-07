import frappe
from frappe import _
from frappe.utils import formatdate, getdate
from frappe.utils.nestedset import get_ancestors_of

from erpnext.stock.doctype.stock_ledger_entry.stock_ledger_entry import (
	StockFreezeError,
	StockLedgerEntry,
)


class CustomStockLedgerEntry(StockLedgerEntry):
	def check_stock_frozen_date(self):
		# standard global freeze (Stock Settings)
		super().check_stock_frozen_date()
		# warehouse level freeze
		check_warehouse_frozen_date(self.posting_date, self.warehouse)


def check_warehouse_frozen_date(posting_date, warehouse):
	if not warehouse:
		return

	# the warehouse itself and its parent groups
	warehouses = [warehouse, *get_ancestors_of("Warehouse", warehouse)]

	frozen_dates = frappe.get_all(
		"Warehouse",
		filters={"name": ["in", warehouses], "custom_stock_frozen_up_to": ["is", "set"]},
		pluck="custom_stock_frozen_up_to",
	)
	if not frozen_dates:
		return

	frozen_upto = max(getdate(d) for d in frozen_dates)

	if getdate(posting_date) <= frozen_upto:
		auth_role = frappe.get_cached_value("Stock Settings", None, "stock_auth_role")
		if not auth_role or auth_role not in frappe.get_roles():
			frappe.throw(
				_("Stock transactions in warehouse {0} before {1} are frozen").format(
					frappe.bold(warehouse), formatdate(frozen_upto)
				),
				StockFreezeError,
			)
