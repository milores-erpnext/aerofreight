# # Copyright (c) 2026, Milores and contributors
# # For license information, please see license.txt

# # import frappe
# from frappe import _


# def execute(filters: dict | None = None):
# 	"""Return columns and data for the report.

# 	This is the main entry point for the report. It accepts the filters as a
# 	dictionary and should return columns and data. It is called by the framework
# 	every time the report is refreshed or a filter is updated.
# 	"""
# 	columns = get_columns()
# 	data = get_data()

# 	return columns, data

# def execute_snapshot_report(filters: dict | None = None):
# 	"""Return columns and data for the report.

# 	This is the main entry point for snapshot report. When 'Synced
# 	Report' is enabled in report, framework will call this method
# 	every time the report is refreshed or a filter is updated. It
# 	accepts the same filters as normal execute. But a utility method -
# 	get_latest_sync, is also imported.

# 	"""
# 	from frappe.database.duckdb.database import get_latest_sync

# 	columns = get_columns()
# 	data = get_data()

# 	return columns, data

# def get_columns() -> list[dict]:
# 	"""Return columns for the report.

# 	One field definition per column, just like a DocType field definition.
# 	"""
# 	return [
# 		{
# 			"label": _("Column 1"),
# 			"fieldname": "column_1",
# 			"fieldtype": "Data",
# 		},
# 		{
# 			"label": _("Column 2"),
# 			"fieldname": "column_2",
# 			"fieldtype": "Int",
# 		},
# 	]


# def get_data() -> list[list]:
# 	"""Return data for the report.

# 	The report data is a list of rows, with each row being a list of cell values.
# 	"""
# 	return [
# 		["Row 1", 1],
# 		["Row 2", 2],
# 	]

import frappe
from frappe import _
from frappe.utils import date_diff, flt, getdate, nowdate


def execute(filters=None):
    filters = frappe._dict(filters or {})
    validate_filters(filters)
    data = get_data(filters)
    columns = get_columns()
    chart = get_chart(data)
    summary = get_summary(data)
    return columns, data, None, chart, summary


def validate_filters(filters):
    if not filters.from_date or not filters.to_date:
        frappe.throw(_("From Date and To Date are mandatory"))
    if getdate(filters.from_date) > getdate(filters.to_date):
        frappe.throw(_("From Date cannot be after To Date"))


def as_list(value):
    """MultiSelectList filters can arrive as list, JSON string or plain string."""
    if not value:
        return []
    if isinstance(value, str):
        try:
            value = frappe.parse_json(value)
        except Exception:
            value = [value]
    if isinstance(value, str):
        value = [value]
    return [v.get("value") if isinstance(v, dict) else v for v in value]


def get_data(filters):
    conditions = ""
    values = {"from_date": filters.from_date, "to_date": filters.to_date}

    companies = as_list(filters.get("company"))
    warehouses = as_list(filters.get("warehouse"))

    if companies:
        conditions += " AND w.company IN %(companies)s"
        values["companies"] = tuple(companies)
    if warehouses:
        conditions += " AND b.warehouse IN %(warehouses)s"
        values["warehouses"] = tuple(warehouses)
    if filters.get("item_group"):
        conditions += " AND i.item_group = %(item_group)s"
        values["item_group"] = filters.item_group

    rows = frappe.db.sql(
        f"""
        SELECT
            w.company, b.warehouse, b.item_code, i.item_name, i.item_group,
            b.actual_qty AS stock_qty, b.stock_value,
            IFNULL(s.sold_qty, 0) AS sold_qty, s.last_sale
        FROM `tabBin` b
        INNER JOIN `tabWarehouse` w ON w.name = b.warehouse
        INNER JOIN `tabItem` i ON i.name = b.item_code
        LEFT JOIN (
            SELECT item_code, warehouse,
                   SUM(-actual_qty) AS sold_qty, MAX(posting_date) AS last_sale
            FROM `tabStock Ledger Entry`
            WHERE is_cancelled = 0
              AND actual_qty < 0
              AND voucher_type IN ('Delivery Note', 'Sales Invoice')
              AND posting_date BETWEEN %(from_date)s AND %(to_date)s
            GROUP BY item_code, warehouse
        ) s ON s.item_code = b.item_code AND s.warehouse = b.warehouse
        WHERE i.is_stock_item = 1 AND i.disabled = 0
          AND (b.actual_qty != 0 OR IFNULL(s.sold_qty, 0) != 0)
          {conditions}
        ORDER BY w.company, b.warehouse, s.sold_qty DESC
        """,
        values,
        as_dict=True,
    )

    months = max(date_diff(filters.to_date, filters.from_date) + 1, 1) / 30.0
    fast = flt(filters.get("fast_threshold") or 50)
    slow = flt(filters.get("slow_threshold") or 10)
    today = getdate(nowdate())

    for r in rows:
        r.avg_monthly_sales = flt(r.sold_qty) / months
        r.days_since_sale = date_diff(today, r.last_sale) if r.last_sale else None
        if r.avg_monthly_sales >= fast:
            r.category = "Fast Moving"
        elif r.avg_monthly_sales < slow:
            r.category = "Slow Moving"
        else:
            r.category = "Average Moving"
    return rows


def get_columns():
    return [
        {"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 150},
        {"label": _("Warehouse"), "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 170},
        {"label": _("Item Code"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 120},
        {"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 180},
        {"label": _("Item Group"), "fieldname": "item_group", "fieldtype": "Link", "options": "Item Group", "width": 120},
        {"label": _("Stock Qty"), "fieldname": "stock_qty", "fieldtype": "Float", "width": 90},
        {"label": _("Stock Value"), "fieldname": "stock_value", "fieldtype": "Currency", "width": 110},
        {"label": _("Sold Qty"), "fieldname": "sold_qty", "fieldtype": "Float", "width": 90},
        {"label": _("Avg Monthly Sales"), "fieldname": "avg_monthly_sales", "fieldtype": "Float", "precision": 2, "width": 120},
        {"label": _("Last Sale"), "fieldname": "last_sale", "fieldtype": "Date", "width": 100},
        {"label": _("Days Since Sale"), "fieldname": "days_since_sale", "fieldtype": "Int", "width": 100},
        {"label": _("Movement"), "fieldname": "category", "fieldtype": "Data", "width": 120},
    ]


def get_chart(data):
    cats = ["Fast Moving", "Average Moving", "Slow Moving"]
    counts = [sum(1 for d in data if d.category == c) for c in cats]
    return {
        "data": {"labels": cats, "datasets": [{"name": _("Items"), "values": counts}]},
        "type": "donut",
        "colors": ["#2e7d32", "#f9a825", "#c62828"],
        "height": 280,
    }


def get_summary(data):
    def count(c):
        return sum(1 for d in data if d.category == c)

    slow_value = sum(flt(d.stock_value) for d in data if d.category == "Slow Moving")
    return [
        {"value": count("Fast Moving"), "label": _("Fast Moving"), "datatype": "Int", "indicator": "Green"},
        {"value": count("Average Moving"), "label": _("Average Moving"), "datatype": "Int", "indicator": "Orange"},
        {"value": count("Slow Moving"), "label": _("Slow Moving"), "datatype": "Int", "indicator": "Red"},
        {"value": slow_value, "label": _("Stock Value Locked in Slow Movers"), "datatype": "Currency", "indicator": "Red"},
    ]
	