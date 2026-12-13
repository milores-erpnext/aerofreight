import frappe
from frappe.utils import getdate
import erpnext.assets.doctype.asset.depreciation as depreciation


def _make_journal_entry_for_depreciation(
	depr_schedule_doc, asset, date, depr_schedule, depr_cost_center,
	depr_series, credit_account, debit_account, accounting_dimensions,
):
	if depr_schedule.journal_entry or getdate(depr_schedule.schedule_date) > getdate(date):
		return

	je = frappe.new_doc("Journal Entry")
	depreciation.setup_journal_entry_metadata(je, depr_schedule_doc, depr_series, depr_schedule, asset)

	credit_entry, debit_entry = depreciation.get_credit_and_debit_entry(
		credit_account, depr_schedule, asset, depr_cost_center, debit_account, accounting_dimensions
	)

	je.append("accounts", credit_entry)
	je.append("accounts", debit_entry)
	je.flags.ignore_permissions = True
	je.submit()


def apply_patch():
	depreciation._make_journal_entry_for_depreciation = _make_journal_entry_for_depreciation
    