
import frappe
from frappe import _
from frappe.utils import flt


# ---------------------------------------------------------
# REPORT EXECUTION
# ---------------------------------------------------------

def execute(filters=None):

    filters = frappe._dict(filters or {})

    validate_filters(filters)

    columns = get_columns()

    data = get_data(filters)

    return columns, data


# ---------------------------------------------------------
# VALIDATE FILTERS
# ---------------------------------------------------------

def validate_filters(filters):

    if not filters.get("from_date"):
        frappe.throw(_("Please select From Date"))

    if not filters.get("to_date"):
        frappe.throw(_("Please select To Date"))

    if filters.from_date > filters.to_date:
        frappe.throw(
            _("From Date cannot be greater than To Date")
        )


# ---------------------------------------------------------
# REPORT COLUMNS
# ---------------------------------------------------------

def get_columns():

    return [

        {
            "fieldname": "supplier",
            "label": _("Supplier"),
            "fieldtype": "Link",
            "options": "Supplier",
            "width": 190,
            "sticky": True
        },

        {
            "fieldname": "purchase_type",
            "label": _("Purchase Type"),
            "fieldtype": "Data",
            "width": 100
        },

        {
            "fieldname": "order_no",
            "label": _("Order No"),
            "fieldtype": "Link",
            "options": "Purchase Order",
            "width": 150
        },

        {
            "fieldname": "order_date",
            "label": _("Order Date"),
            "fieldtype": "Date",
            "width": 100
        },

        {
            "fieldname": "required_date",
            "label": _("Req Date"),
            "fieldtype": "Date",
            "width": 100
        },

        {
            "fieldname": "item_name",
            "label": _("Item"),
            "fieldtype": "Data",
            "width": 200
        },

        {
            "fieldname": "item_code",
            "label": _("Code"),
            "fieldtype": "Link",
            "options": "Item",
            "width": 120
        },

        {
            "fieldname": "currency",
            "label": _("Cur"),
            "fieldtype": "Link",
            "options": "Currency",
            "width": 65
        },

        {
            "fieldname": "conversion_rate",
            "label": _("Roe"),
            "fieldtype": "Float",
            "precision": 4,
            "width": 75
        },

        {
            "fieldname": "rate",
            "label": _("Rate"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 100
        },

        {
            "fieldname": "uom",
            "label": _("Unit"),
            "fieldtype": "Link",
            "options": "UOM",
            "width": 75
        },

        {
            "fieldname": "qty",
            "label": _("Qty"),
            "fieldtype": "Float",
            "width": 90
        },

        {
            "fieldname": "amount",
            "label": _("Amount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 110
        },

        {
            "fieldname": "discount",
            "label": _("Discount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 100
        },

        {
            "fieldname": "total_amount",
            "label": _("Total Amount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 115
        },

        {
            "fieldname": "landed_qty",
            "label": _("Landed Quantity"),
            "fieldtype": "Float",
            "width": 105
        },

        {
            "fieldname": "landed_unit",
            "label": _("Landed Unit"),
            "fieldtype": "Link",
            "options": "UOM",
            "width": 85
        },

        {
            "fieldname": "landed_rate",
            "label": _("Landed Rate (L.Cur)"),
            "fieldtype": "Currency",
            "options": "company_currency",
            "width": 125
        },

        {
            "fieldname": "landed_cost",
            "label": _("Landed Cost (L.Cur)"),
            "fieldtype": "Currency",
            "options": "company_currency",
            "width": 125
        }
    ]


# ---------------------------------------------------------
# GET PURCHASE ORDER DATA
# ---------------------------------------------------------

def get_data(filters):

    purchase_type_field = get_purchase_type_field()

    purchase_type_select = (
        f"po.`{purchase_type_field}`"
        if purchase_type_field
        else "''"
    )

    conditions = [
        "po.docstatus = 1",
        "po.transaction_date BETWEEN %(from_date)s AND %(to_date)s"
    ]

    if filters.get("supplier"):
        conditions.append(
            "po.supplier = %(supplier)s"
        )

    if filters.get("company"):
        conditions.append(
            "po.company = %(company)s"
        )

    if filters.get("purchase_type") and purchase_type_field:
        conditions.append(
            f"po.`{purchase_type_field}` = %(purchase_type)s"
        )

    if filters.get("item_code"):
        conditions.append(
            "poi.item_code = %(item_code)s"
        )

    where_clause = " AND ".join(conditions)

    query = f"""

        SELECT

            po.name AS order_no,

            po.supplier,

            po.supplier_name,

            po.transaction_date AS order_date,

            poi.schedule_date AS required_date,

            {purchase_type_select} AS purchase_type,

            po.currency,

            po.conversion_rate,

            po.company,

            poi.name AS po_item,

            poi.item_code,

            poi.item_name,

            poi.uom,

            poi.qty,

            poi.rate,

            poi.amount,

            poi.discount_amount,

            poi.net_amount,

            poi.base_net_amount,

            COALESCE(received.received_qty, 0)
                AS landed_qty,

            COALESCE(received.stock_qty, 0)
                AS stock_qty,

            received.stock_uom
                AS landed_unit,

            COALESCE(lcv_cost.landed_cost, 0)
                AS landed_cost,

            COALESCE(lcv_cost.landed_cost, 0)
                / NULLIF(received.stock_qty, 0)
                AS landed_rate,

            company.default_currency
                AS company_currency

        FROM

            `tabPurchase Order` po

        INNER JOIN

            `tabPurchase Order Item` poi
            ON poi.parent = po.name

        INNER JOIN

            `tabCompany` company
            ON company.name = po.company


        # -------------------------------------------------
        # SUBMITTED PURCHASE RECEIPT QUANTITY
        # -------------------------------------------------

        LEFT JOIN (

            SELECT

                pri.purchase_order_item,

                SUM(pri.qty) AS received_qty,

                SUM(pri.stock_qty) AS stock_qty,

                MAX(pri.stock_uom) AS stock_uom

            FROM

                `tabPurchase Receipt Item` pri

            INNER JOIN

                `tabPurchase Receipt` pr
                ON pr.name = pri.parent

            WHERE

                pr.docstatus = 1

                AND pri.purchase_order_item IS NOT NULL

            GROUP BY

                pri.purchase_order_item

        ) received

            ON received.purchase_order_item = poi.name


        # -------------------------------------------------
        # SUBMITTED LANDED COST VOUCHER DATA
        # -------------------------------------------------

        LEFT JOIN (

            SELECT

                pri.purchase_order_item,

                SUM(lci.applicable_charges) AS landed_cost

            FROM

                `tabLanded Cost Item` lci

            INNER JOIN

                `tabLanded Cost Voucher` lcv
                ON lcv.name = lci.parent

            INNER JOIN

                `tabPurchase Receipt` pr
                ON pr.name = lci.receipt_document

            INNER JOIN

                `tabPurchase Receipt Item` pri
                ON pri.name = lci.purchase_receipt_item
                AND pri.parent = pr.name

            WHERE

                # Only submitted Landed Cost Vouchers
                lcv.docstatus = 1

                # Only submitted Purchase Receipts
                AND pr.docstatus = 1

                # Only Purchase Receipt references
                AND lci.receipt_document_type = 'Purchase Receipt'

                AND pri.purchase_order_item IS NOT NULL

            GROUP BY

                pri.purchase_order_item

        ) lcv_cost

            ON lcv_cost.purchase_order_item = poi.name


        WHERE

            {where_clause}

        ORDER BY

            po.supplier,

            po.transaction_date,

            po.name,

            poi.idx

    """

    records = frappe.db.sql(
        query,
        filters,
        as_dict=True
    )

    return build_report_data(records)


# ---------------------------------------------------------
# PURCHASE TYPE FIELD
# ---------------------------------------------------------

def get_purchase_type_field():

    meta = frappe.get_meta("Purchase Order")

    possible_fields = [
        "custom_purchase_type",
        "purchase_type"
    ]

    for fieldname in possible_fields:

        if meta.has_field(fieldname):
            return fieldname

    return None


# ---------------------------------------------------------
# BUILD SUPPLIER-WISE DATA
# ---------------------------------------------------------

def build_report_data(records):

    data = []

    supplier_totals = {}
    grand_totals = {}

    for row in records:

        supplier = row.supplier

        currency = row.currency

        key = (supplier, currency)

        if key not in supplier_totals:

            supplier_totals[key] = {
                "qty": 0,
                "amount": 0,
                "discount": 0,
                "total_amount": 0,
                "landed_qty": 0,
                "landed_cost": 0
            }

        if currency not in grand_totals:

            grand_totals[currency] = {
                "qty": 0,
                "amount": 0,
                "discount": 0,
                "total_amount": 0
            }

        qty = flt(row.qty)

        amount = flt(row.amount)

        discount = flt(row.discount_amount)

        total_amount = flt(row.net_amount)

        landed_qty = flt(row.landed_qty)

        landed_cost = flt(row.landed_cost)

        # -------------------------------------------------
        # ITEM ROW
        # -------------------------------------------------

        data.append({

            "supplier": row.supplier_name or supplier,

            "purchase_type": row.purchase_type,

            "order_no": row.order_no,

            "order_date": row.order_date,

            "required_date": row.required_date,

            "item_name": row.item_name,

            "item_code": row.item_code,

            "currency": currency,

            "conversion_rate": flt(row.conversion_rate),

            "rate": flt(row.rate),

            "uom": row.uom,

            "qty": qty,

            "amount": amount,

            "discount": discount,

            "total_amount": total_amount,

            "landed_qty": landed_qty,

            "landed_unit": row.landed_unit,

            "landed_rate": flt(row.landed_rate),

            "landed_cost": landed_cost,

            "company_currency": row.company_currency

        })

        # -------------------------------------------------
        # SUPPLIER TOTALS
        # -------------------------------------------------

        totals = supplier_totals[key]

        totals["qty"] += qty

        totals["amount"] += amount

        totals["discount"] += discount

        totals["total_amount"] += total_amount

        totals["landed_qty"] += landed_qty

        totals["landed_cost"] += landed_cost

        # -------------------------------------------------
        # GRAND TOTALS BY CURRENCY
        # -------------------------------------------------

        grand = grand_totals[currency]

        grand["qty"] += qty

        grand["amount"] += amount

        grand["discount"] += discount

        grand["total_amount"] += total_amount

    # -----------------------------------------------------
    # APPEND SUPPLIER TOTAL ROWS
    # -----------------------------------------------------

    current_supplier = None
    current_currency = None

    final_data = []

    for row in data:

        key = (
            next(
                (
                    supplier
                    for supplier, currency in supplier_totals
                    if supplier == next(
                        (
                            r.supplier
                            for r in records
                            if r.supplier_name == row["supplier"]
                            and r.currency == row["currency"]
                        ),
                        None
                    )
                    and currency == row["currency"]
                ),
                None
            ),
            row["currency"]
        )

        # Supplier transition

        if (
            current_supplier is not None
            and (
                current_supplier != row["supplier"]
                or current_currency != row["currency"]
            )
        ):

            append_supplier_total(
                final_data,
                supplier_totals,
                current_supplier_key
            )

        final_data.append(row)

        current_supplier = row["supplier"]

        current_currency = row["currency"]

        current_supplier_key = key

    if current_supplier is not None:

        append_supplier_total(
            final_data,
            supplier_totals,
            current_supplier_key
        )

    # -----------------------------------------------------
    # GRAND TOTAL ROWS
    # -----------------------------------------------------

    for currency, totals in grand_totals.items():

        final_data.append({

            "supplier": _("GRAND TOTAL"),

            "currency": currency,

            "rate": "",

            "qty": totals["qty"],

            "amount": totals["amount"],

            "discount": totals["discount"],

            "total_amount": totals["total_amount"],

            "is_grand_total": 1,

            "company_currency": currency

        })

    return final_data


# ---------------------------------------------------------
# SUPPLIER TOTAL ROW
# ---------------------------------------------------------

def append_supplier_total(data, totals_dict, key):

    if key not in totals_dict:
        return

    totals = totals_dict[key]

    data.append({

        "supplier": _("Supplier Total"),

        "currency": key[1],

        "qty": totals["qty"],

        "amount": totals["amount"],

        "discount": totals["discount"],

        "total_amount": totals["total_amount"],

        "landed_qty": totals["landed_qty"],

        "landed_cost": totals["landed_cost"],

        "is_total_row": 1

    })
