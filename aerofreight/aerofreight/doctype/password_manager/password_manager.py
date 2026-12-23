# Copyright (c) 2026, Milores and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.password import get_decrypted_password

class PasswordManager(Document):
    def validate(self):
        value = self.password

        # Skip new entries, empty values and unchanged passwords
        if self.is_new() or not value or set(value) == {"*"}:
            return

        old = get_decrypted_password(
            self.doctype, self.name, "password", raise_exception=False
        )
        mask = "*" * len(old or "")

        if old and value.startswith(mask):
            # "****12" becomes old password + "12"
            self.password = old + value[len(mask):]
        elif "***" in value:
            frappe.throw(_("Clear the Password field and type the full password"))

def _get_employee(user):
    return frappe.db.get_value("Employee", {"user_id": user}, "name")

def user_can_view_password(doc, user=None):
    user = user or frappe.session.user

    if user == "Administrator":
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



@frappe.whitelist()
def get_employee_names(docname):
    doc = frappe.get_doc("Password Manager", docname)

    # Verify access to the Password Manager document
    doc.check_permission("read")

    employee_ids = [row.employee for row in doc.employees if row.employee]

    if not employee_ids:
        return {}

    employees = frappe.get_all(
        "Employee",
        filters={"name": ["in", employee_ids]},
        fields=["name", "employee_name"],
    )

    return {
        employee.name: employee.employee_name
        for employee in employees
    }


@frappe.whitelist()
def get_employee_name(employee):
    frappe.has_permission("Password Manager", "create", throw=True)
    return frappe.db.get_value("Employee", employee, "employee_name")




def get_permission_query_conditions(user=None):
    user = user or frappe.session.user

    if user == "Administrator":
        return ""

    conditions = [
        f"""(
            `tabPassword Manager`.owner = {frappe.db.escape(user)}
            AND `tabPassword Manager`.show_password != 'Only to selected employees'
        )""",
        "`tabPassword Manager`.show_password = 'To All'",
    ]

    employee = _get_employee(user)

    if employee:
        child_doctype = frappe.get_meta("Password Manager").get_field("employees").options

        conditions.append(f"""(
            `tabPassword Manager`.show_password = 'Only to selected employees'
            AND EXISTS (
                SELECT 1 FROM `tab{child_doctype}` emp
                WHERE emp.parent = `tabPassword Manager`.name
                AND emp.parenttype = 'Password Manager'
                AND emp.parentfield = 'employees'
                AND emp.employee = {frappe.db.escape(employee)}
            )
        )""")

    return "(" + " OR ".join(conditions) + ")"



def has_permission(doc, ptype=None, user=None):
    user = user or frappe.session.user

    if user == "Administrator" or ptype == "create" or doc.is_new():
        return True

    # Check the saved option, not unsaved changes from the browser
    visibility = frappe.db.get_value("Password Manager", doc.name, "show_password")

    # Tagged employees can see, edit and delete
    if visibility == "Only to selected employees":
        if ptype not in (None, "read", "write", "delete"):
            return False

        employee = _get_employee(user)
        return bool(employee) and bool(frappe.db.exists(
            frappe.get_meta("Password Manager").get_field("employees").options,
            {
                "parent": doc.name,
                "parenttype": "Password Manager",
                "parentfield": "employees",
                "employee": employee,
            },
        ))

    if doc.owner == user:
        return True

    if visibility == "To All":
        return ptype in (None, "read", "write", "delete")

    return False