
import frappe
from frappe import _
from frappe.utils import flt

from erpnext.assets.report.fixed_asset_register import fixed_asset_register as original_report

from erpnext.assets.report.fixed_asset_register.fixed_asset_register import (
    execute as original_execute,
)


def execute(filters=None):

    filters = frappe._dict(filters or {})

    # -----------------------------------------
    # Execute Original Fixed Asset Register
    # -----------------------------------------

    original_report.get_conditions(filters)

    columns, data, message, chart = original_execute(filters)

    # -----------------------------------------
    # Skip grouped reports
    # -----------------------------------------

    if filters.get("group_by") in ("Asset Category", "Location"):
        return columns, data, message, chart

    if not data:
        return columns, data, message, chart

    asset_ids = [
        row.get("asset_id")
        for row in data
        if row.get("asset_id")
    ]

    if not asset_ids:
        return columns, data, message, chart

    # -----------------------------------------
    # Get Selected Finance Book
    # -----------------------------------------

    company_default_fb = frappe.get_cached_value(
        "Company",
        filters.company,
        "default_finance_book"
    )

    if filters.get("include_default_book_assets") and company_default_fb:
        finance_book = company_default_fb
    elif filters.get("finance_book"):
        finance_book = filters.finance_book
    else:
        finance_book = None

    # -----------------------------------------
    # 1. Depreciation Percentage Mapping
    # -----------------------------------------

    depreciation_rate_map = get_depreciation_rate_map(
        asset_ids,
        finance_book
    )

    # -----------------------------------------
    # 2. Appreciation Amount Mapping
    # -----------------------------------------

    appreciation_map = original_report.get_asset_value_adjustment_map(
        filters,
        finance_book
    )

    # -----------------------------------------
    # 3. Sales Details Mapping
    # -----------------------------------------

    sales_details_map = get_asset_sales_details(asset_ids)

    # -----------------------------------------
    # Update Original Report Data
    # -----------------------------------------

    for row in data:

        asset_id = row.get("asset_id")

        if not asset_id:
            continue

        # -------------------------------------
        # Depreciation Percentage
        # -------------------------------------

        depreciation_percentage = depreciation_rate_map.get(
            asset_id
        )

        # -------------------------------------
        # Closing Accumulated Depreciation
        # -------------------------------------

        opening_depreciation = flt(
            row.get("opening_accumulated_depreciation")
        )

        annual_depreciation = flt(
            row.get("depreciated_amount")
        )

        closing_accumulated_depreciation = (
            opening_depreciation + annual_depreciation
        )

        # -------------------------------------
        # Appreciation Amount
        # -------------------------------------

        net_adjustment = flt(
            appreciation_map.get(asset_id, 0)
        )

        appreciation_amount = max(net_adjustment, 0)

        # -------------------------------------
        # Sales Details
        # -------------------------------------

        sales_details = sales_details_map.get(asset_id, {})

        sales_value = flt(
            sales_details.get("sales_value", 0)
        )

        profit_loss_on_sale = flt(
            sales_details.get("profit_loss_on_sale", 0)
        )

        sales_date = sales_details.get("sales_date")

        # -------------------------------------
        # Update Row
        # -------------------------------------

        row.update({
            "depreciation_percentage": depreciation_percentage,
            "closing_accumulated_depreciation": (
                closing_accumulated_depreciation
            ),
            "appreciation_amount": appreciation_amount,

            "sales_value": sales_value,
            "profit_loss_on_sale": profit_loss_on_sale,
            "sales_date": sales_date,
        })

    # -----------------------------------------
    # Add Custom Columns
    # -----------------------------------------

    custom_columns = [
        {
            "label": _("Depreciation Percentage"),
            "fieldname": "depreciation_percentage",
            "fieldtype": "Percent",
            "width": 150,
        },
        {
            "label": _("Closing Accumulated Depreciation"),
            "fieldname": "closing_accumulated_depreciation",
            "fieldtype": "Currency",
            "options": "Company:company:default_currency",
            "width": 200,
        },
        {
            "label": _("Appreciation Amount"),
            "fieldname": "appreciation_amount",
            "fieldtype": "Currency",
            "options": "Company:company:default_currency",
            "width": 150,
        },
        {
            "label": _("Sales Value"),
            "fieldname": "sales_value",
            "fieldtype": "Currency",
            "options": "Company:company:default_currency",
            "width": 130,
        },
        {
            "label": _("Profit/Loss on Sale of Asset"),
            "fieldname": "profit_loss_on_sale",
            "fieldtype": "Currency",
            "options": "Company:company:default_currency",
            "width": 190,
        },
        {
            "label": _("Sales Date"),
            "fieldname": "sales_date",
            "fieldtype": "Date",
            "width": 120,
        },
    ]

    # Insert after Depreciated Amount
    depreciation_idx = next(
        (
            i for i, col in enumerate(columns)
            if col.get("fieldname") == "depreciated_amount"
        ),
        len(columns) - 1,
    )

    for index, column in enumerate(custom_columns, start=1):
        columns.insert(depreciation_idx + index, column)

    return columns, data, message, chart


# =====================================================
# 1. Depreciation Percentage Mapping
# =====================================================

def get_depreciation_rate_map(asset_ids, finance_book):

    records = frappe.get_all(
        "Asset Finance Book",
        filters={
            "parent": ["in", asset_ids],
            "parenttype": "Asset",
        },
        fields=[
            "parent",
            "finance_book",
            "depreciation_method",
            "rate_of_depreciation",
            "total_number_of_depreciations",
            "frequency_of_depreciation",
            "idx",
        ],
        order_by="parent asc, idx asc",
        ignore_permissions=True,
    )

    grouped_records = {}

    for record in records:
        grouped_records.setdefault(
            record.parent, []
        ).append(record)

    rate_map = {}

    for asset_id, books in grouped_records.items():

        selected_book = None

        if finance_book:
            selected_book = next(
                (
                    book for book in books
                    if book.finance_book == finance_book
                ),
                None,
            )

        if not selected_book:
            selected_book = next(
                (
                    book for book in books
                    if not book.finance_book
                ),
                None,
            )

        if not selected_book and books:
            selected_book = books[0]

        if not selected_book:
            continue

        method = selected_book.depreciation_method

        if method == "Written Down Value":

            rate = flt(
                selected_book.rate_of_depreciation
            )

        elif method == "Straight Line":

            total_depreciations = flt(
                selected_book.total_number_of_depreciations
            )

            frequency = flt(
                selected_book.frequency_of_depreciation
            )

            rate = (
                (100 * 12) / (total_depreciations * frequency)
                if total_depreciations and frequency
                else None
            )

        elif method == "Double Declining Balance":

            total_depreciations = flt(
                selected_book.total_number_of_depreciations
            )

            frequency = flt(
                selected_book.frequency_of_depreciation
            )

            rate = (
                (200 * 12) / (total_depreciations * frequency)
                if total_depreciations and frequency
                else None
            )

        else:
            rate = None

        rate_map[asset_id] = rate

    return rate_map


# =====================================================
# 2. Asset Sales Details
# =====================================================

def get_asset_sales_details(asset_ids):
    """
    Fetch asset sale information from submitted Sales Invoices.

    Sales Value:
        Sales Invoice Item.base_net_amount (company currency)

    Sales Date:
        Asset.disposal_date

    Profit/Loss:
        GL Entry movement in Company's disposal account.

        Positive = Profit
        Negative = Loss
    """

    sales_details_map = {}

    # -----------------------------------------
    # Fetch Asset Disposal Details
    # -----------------------------------------

    assets = frappe.get_all(
        "Asset",
        filters={
            "name": ["in", asset_ids],
        },
        fields=[
            "name",
            "company",
            "disposal_date",
            "status",
        ],
        ignore_permissions=True,
    )

    asset_map = {
        asset.name: asset
        for asset in assets
    }

    # -----------------------------------------
    # Fetch Submitted Sales Invoice Items
    # -----------------------------------------

    invoice_items = frappe.db.sql(
        """
        SELECT
            sii.asset AS asset_id,
            si.name AS sales_invoice,
            si.posting_date,
            SUM(sii.base_net_amount) AS sales_value

        FROM `tabSales Invoice Item` sii

        INNER JOIN `tabSales Invoice` si
            ON si.name = sii.parent

        WHERE
            sii.asset IN %(asset_ids)s
            AND si.docstatus = 1
            AND si.is_return = 0

        GROUP BY
            sii.asset,
            si.name,
            si.posting_date

        ORDER BY
            si.posting_date DESC
        """,
        {
            "asset_ids": tuple(asset_ids),
        },
        as_dict=True,
    )

    # -----------------------------------------
    # Select Sale Invoice for Each Asset
    # -----------------------------------------

    for item in invoice_items:

        asset_id = item.asset_id

        if asset_id not in asset_map:
            continue

        asset = asset_map[asset_id]

        # Match disposal date with invoice posting date
        if asset.disposal_date:
            if str(item.posting_date) != str(asset.disposal_date):
                # Keep as fallback if no matching invoice is found
                pass

        existing = sales_details_map.get(asset_id)

        if not existing:
            sales_details_map[asset_id] = {
                "sales_invoice": item.sales_invoice,
                "sales_value": flt(item.sales_value),
                "sales_date": asset.disposal_date or item.posting_date,
                "profit_loss_on_sale": 0,
            }

        elif (
            asset.disposal_date
            and str(item.posting_date) == str(asset.disposal_date)
        ):
            sales_details_map[asset_id] = {
                "sales_invoice": item.sales_invoice,
                "sales_value": flt(item.sales_value),
                "sales_date": asset.disposal_date,
                "profit_loss_on_sale": 0,
            }

    # -----------------------------------------
    # Fetch Company's Disposal Accounts
    # -----------------------------------------

    companies = list({
        asset.company
        for asset in assets
        if asset.company
    })

    disposal_accounts = {}

    if companies:

        company_records = frappe.get_all(
            "Company",
            filters={
                "name": ["in", companies],
            },
            fields=[
                "name",
                "disposal_account",
            ],
            ignore_permissions=True,
        )

        disposal_accounts = {
            company.name: company.disposal_account
            for company in company_records
            if company.disposal_account
        }

    # -----------------------------------------
    # Fetch Profit/Loss from GL Entries
    # -----------------------------------------

    invoice_names = list({
        details["sales_invoice"]
        for details in sales_details_map.values()
        if details.get("sales_invoice")
    })

    account_names = list(set(disposal_accounts.values()))

    if invoice_names and account_names:

        gl_entries = frappe.get_all(
            "GL Entry",
            filters={
                "voucher_type": "Sales Invoice",
                "voucher_no": ["in", invoice_names],
                "account": ["in", account_names],
                "is_cancelled": 0,
            },
            fields=[
                "voucher_no",
                "account",
                "debit",
                "credit",
            ],
            ignore_permissions=True,
        )

        # Map Sales Invoice to Asset
        invoice_asset_map = {}

        for asset_id, details in sales_details_map.items():
            invoice_asset_map.setdefault(
                details["sales_invoice"],
                asset_id
            )

        for entry in gl_entries:

            asset_id = invoice_asset_map.get(
                entry.voucher_no
            )

            if not asset_id:
                continue

            # Credit = Profit
            # Debit = Loss
            profit_loss = (
                flt(entry.credit) - flt(entry.debit)
            )

            sales_details_map[asset_id][
                "profit_loss_on_sale"
            ] += profit_loss

    return sales_details_map
