# Copyright (c) 2026, Milores and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

class PasswordManager(Document):
	pass

def _get_employee(user):
    return frappe.db.get_value("Employee", {"user_id": user}, "name")

def user_can_view_password(doc, user=None):
    user = user or frappe.session.user

    if doc.show_password == "Only to me" and doc.owner == frappe.session.user:
        return True
    if doc.show_password == "To All":
        return True
    if doc.show_password == "Only to selected employees":
        emp = _get_employee(user)
        return bool(emp) and emp in [d.employee for d in doc.employees]
    return False

@frappe.whitelist()
def get_password_value(docname):
    doc = frappe.get_doc("Password Manager", docname)
    if not user_can_view_password(doc):
        frappe.throw(_("You are not allowed to view this password"), frappe.PermissionError)
    return doc.get_password("password")
