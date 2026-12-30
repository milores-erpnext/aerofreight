import frappe
from frappe.core.doctype.report.report import Report

restricted_roles = {
    "Purchase Master Manager",
    "Purchase User",
    "Sales Master Manager",
    "Sales User",
    "Stock Manager",
    "Stock User"
}


class CustomReport(Report):

    def is_permitted(self):

        # Other reports work as usual
        if self.name != "Stock Ledger":
            return super().is_permitted()

        if frappe.session.user == "Administrator":
            return True

        # Block only when the user has ALL six roles
        return not restricted_roles.issubset(frappe.get_roles())