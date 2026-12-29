import frappe
from frappe.utils import flt

def validate_sales_invoice(doc, method=None):
    if doc.is_return:
        return

    sources = [
        ("so_detail", "Sales Order Item", "Sales Order"),
        ("dn_detail", "Delivery Note Item", "Delivery Note"),
    ]

    for field, source_doctype, label in sources:

        # Calculate total quantity per source row
        current = {}

        for item in doc.items:
            key = item.get(field)

            if key:
                current[key] = current.get(key, 0) + flt(item.qty)

        for key, qty in current.items():

            # Get quantity used in other draft and submitted invoices
            used = frappe.db.sql(f"""
                SELECT COALESCE(SUM(sii.qty), 0)
                FROM `tabSales Invoice Item` sii
                INNER JOIN `tabSales Invoice` si
                    ON si.name = sii.parent
                WHERE sii.{field} = %s
                    AND si.docstatus < 2
                    AND si.is_return = 0
                    AND si.name != %s
            """, (key, doc.name or ""))[0][0]

            source = frappe.db.get_value(
                source_doctype,
                key,
                ["qty", "item_code", "parent"],
                as_dict=True
            )

            if not source:
                continue

            available = flt(source.qty) - flt(used)

            if flt(qty - available, 6) > 0:
                frappe.throw(
                    f"Item {source.item_code}: only "
                    f"{max(available, 0)} qty is left to invoice "
                    f"against {label} {source.parent} "
                    f"(draft invoices included). "
                    f"You entered {qty}."
                )
