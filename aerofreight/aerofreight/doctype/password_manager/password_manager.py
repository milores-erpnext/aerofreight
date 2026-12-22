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

    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return True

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



def get_permission_query_conditions(user=None):
    user = user or frappe.session.user

    # Only the actual Administrator account can see all records
    if user == "Administrator":
        return ""

    # Show only records created by the logged-in user
    return f"`tabPassword Manager`.owner = {frappe.db.escape(user)}"


def has_permission(doc, user=None, permission_type=None):
    user = user or frappe.session.user

    # Actual Administrator account can access all records
    if user == "Administrator":
        return True

    # Other users can access only their own records
    return doc.owner == user