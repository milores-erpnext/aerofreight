import frappe
from frappe import _
from frappe.utils.data import strip_html
from frappe.desk.doctype.notification_log.notification_log import (
	enqueue_create_notification,
	get_title,
	get_title_html,
)
from frappe.utils import getdate, today
import io, zipfile, json
from frappe.utils.pdf import get_pdf


@frappe.whitelist()
def get_accounts_manager_for_custodian(custodian):
	"""
	Given an Asset's custodian (Employee), resolve the Accounts Manager user
	based on the Employee's Company and the Asset Manager Alignment table
	in Aero Settings. Returns a dict with the user and their full name.
	"""
	if not custodian:
		return {"user": "", "full_name": ""}

	company = frappe.db.get_value("Employee", custodian, "company")
	if not company:
		return {"user": "", "full_name": ""}

	settings = frappe.get_single("Aero Settings")

	alignment_user = None
	for row in settings.asset_manager_alignment or []:
		if row.company == company:
			alignment_user = row.user
			break

	if not alignment_user:
		return {"user": "", "full_name": ""}

	full_name = frappe.db.get_value("User", alignment_user, "full_name") or ""

	return {"user": alignment_user, "full_name": full_name}

@frappe.whitelist()
def add(args=None):
	"""add in someone's to do list
	args = {
			"assign_to": [],
			"doctype": ,
			"name": ,
			"description": ,
			"assignment_rule":
	}

	"""
	return _add(args, ignore_permissions=False)


def _add(args=None, *, ignore_permissions=False):
	if not args:
		args = frappe.local.form_dict
		
	original_doctype = args["doctype"]
	original_name = args["name"]

	if original_doctype == "Customer":
		kyc = frappe.db.get_value(
			"KYC",
			{
				"parent": original_name,
				"parenttype": "Customer",
				"parentfield": "custom_kyc",
			},
			"name",
		)
		
		if kyc:
			reference_type = "KYC"
			reference_name = kyc
	else:
		reference_type = original_doctype
		reference_name = original_name

	users_with_duplicate_todo = []
	shared_with_users = []

	for assign_to in frappe.parse_json(args.get("assign_to")):
		filters = {
			"reference_type": reference_type,
			"reference_name": reference_name,
			"status": "Open",
			"allocated_to": assign_to,
		}
		if not ignore_permissions:
			frappe.get_doc(args["doctype"], args["name"]).check_permission()

		if frappe.get_all("ToDo", filters=filters):
			users_with_duplicate_todo.append(assign_to)
		else:
			from frappe.utils import nowdate

			description = args.get("description") or ""
			has_content = strip_html(description) or "<img" in description
			if not has_content:
				args["description"] = _("Assignment for {0} {1}").format(args["doctype"], args["name"])

			d = frappe.get_doc(
				{
					"doctype": "ToDo",
					"allocated_to": assign_to,
					"reference_type": reference_type,
					"reference_name": str(reference_name),
					"description": args.get("description"),
					"priority": args.get("priority", "Medium"),
					"status": "Open",
					"date": args.get("date", nowdate()),
					"assigned_by": args.get("assigned_by", frappe.session.user),
					"assignment_rule": args.get("assignment_rule"),
				}
			).insert(ignore_permissions=True)

			# set assigned_to if field exists
			if frappe.get_meta(args["doctype"]).get_field("assigned_to"):
				frappe.db.set_value(args["doctype"], args["name"], "assigned_to", assign_to)

			doc = frappe.get_doc(args["doctype"], args["name"])

			# if assignee does not have permissions, share or inform
			if not frappe.has_permission(doc=doc, user=assign_to):
				if frappe.get_system_settings("disable_document_sharing"):
					msg = _("User {0} is not permitted to access this document.").format(
						frappe.bold(assign_to)
					)
					msg += "<br>" + _(
						"As document sharing is disabled, please give them the required permissions before assigning."
					)
					frappe.throw(msg, title=_("Missing Permission"))
				else:
					frappe.share.add(doc.doctype, str(doc.name), assign_to)
					shared_with_users.append(assign_to)

			# make this document followed by assigned user
			if frappe.get_cached_value("User", assign_to, "follow_assigned_documents"):
				_follow_document(
					args["doctype"], args["name"], assign_to, ignore_permissions=ignore_permissions
				)

			# notify
			notify_assignment(
				d.assigned_by,
				d.allocated_to,
				d.reference_type,
				d.reference_name,
				action="ASSIGN",
				description=args.get("description"),
			)

	if shared_with_users:
		user_list = format_message_for_assign_to(shared_with_users)
		frappe.msgprint(
			_("Shared with the following Users with Read access:{0}").format(user_list, alert=True)
		)

	if users_with_duplicate_todo:
		user_list = format_message_for_assign_to(users_with_duplicate_todo)
		frappe.msgprint(_("Already in the following Users ToDo list:{0}").format(user_list, alert=True))

	return get(args)


def notify_assignment(assigned_by, allocated_to, doc_type, doc_name, action="CLOSE", description=None):
	"""
	Notify assignee that there is a change in assignment
	"""
	if not (assigned_by and allocated_to and doc_type and doc_name):
		return

	assigned_user = frappe.db.get_value("User", allocated_to, ["language", "enabled"], as_dict=True)

	# return if self assigned or user disabled
	if assigned_by == allocated_to or not assigned_user.enabled:
		return

	# Search for email address in description -- i.e. assignee
	user_name = frappe.get_cached_value("User", frappe.session.user, "full_name")
	title = get_title(doc_type, doc_name)
	description_html = f"<div>{description}</div>" if description else None

	if action == "CLOSE":
		subject = _("Your assignment on {0} {1} has been removed by {2}", lang=assigned_user.language).format(
			frappe.bold(_(doc_type)), get_title_html(title), frappe.bold(user_name)
		)
	else:
		user_name = frappe.bold(user_name)
		document_type = frappe.bold(_(doc_type, lang=assigned_user.language))
		title = get_title_html(title)
		subject = _("{0} assigned a new task {1} {2} to you", lang=assigned_user.language).format(
			user_name, document_type, title
		)

	notification_doc = {
		"type": "Assignment",
		"document_type": doc_type,
		"subject": subject,
		"document_name": doc_name,
		"from_user": frappe.session.user,
		"email_content": description_html,
	}

	enqueue_create_notification(allocated_to, notification_doc)

def format_message_for_assign_to(users):
	return "<br><br>" + "<br>".join(users)

def get(args=None):
	"""get assigned to"""
	if not args:
		args = frappe.local.form_dict

	reference_type = args.get("doctype")
	reference_name = args.get("name")

	if reference_type == "Customer":
		kyc = frappe.db.get_value(
			"KYC",
			{
				"parent": reference_name,
				"parenttype": "Customer",
				"parentfield": "custom_kyc",
			},
			"name",
		)

		if kyc:
			reference_type = "KYC"
			reference_name = kyc

	return frappe.get_all(
		"ToDo",
		fields=["allocated_to as owner", "name"],
		filters={
			"reference_type": reference_type,
			"reference_name": reference_name,
			"status": ("not in", ("Cancelled", "Closed")),
		},
		limit=5,
	)

def disable_expired_customers():
	current_date = getdate(today())

	# Get all enabled customers with KYC records
	customers = frappe.get_all(
		"Customer",
		filters={"disabled": 0},
		fields=["name"]
	)

	for customer in customers:
		# Check if any KYC document is expired
		expired = frappe.db.exists(
			"KYC",
			{
				"parent": customer.name,
				"parenttype": "Customer",
				"date": ("<=", current_date)
			}
		)

		if expired:
			frappe.db.set_value("Customer", customer.name, "disabled", 1)

	frappe.db.commit()
	
import frappe
from frappe import _
from frappe.utils import get_url_to_form


@frappe.whitelist()
def reschedule_opportunity(opportunity_name):
	# Get original opportunity
	original = frappe.get_doc("Opportunity", opportunity_name)

	# Create duplicate
	new_doc = frappe.copy_doc(original)
	new_doc.custom_date = original.custom_reschedule
	new_doc.custom_reschedule_check = 0
	new_doc.custom_reschedule = None

	# Insert new opportunity
	new_doc.insert(ignore_permissions=True)

	# Optional: Update original opportunity status
	original.custom_reschedule_check = 1
	original.save(ignore_permissions=True)

	# Send email
	if new_doc.custom_assigned_to:
		frappe.sendmail(
			recipients=[new_doc.custom_assigned_to],
			subject=f"Opportunity Rescheduled - {new_doc.name}",
			message=f"""
				Dear User,

				A new Opportunity has been created through the reschedule process.

				<b>Customer:</b> {new_doc.customer_name}<br>
				<b>Opportunity:</b> {new_doc.name}<br>
				<b>Rescheduled Date:</b> {new_doc.custom_date}<br><br>

				<a href="{get_url_to_form('Opportunity', new_doc.name)}">
					Open Opportunity
				</a>

				<br><br>
				Thank you.
			""",
		)

	frappe.db.commit()

	return new_doc.name

@frappe.whitelist()
def custom_aero_cancel_payment_entry(name, status):
	doc = frappe.get_doc("Payment Entry", name)

	if doc.docstatus != 1:
		frappe.throw("Only submitted document can be cancelled")

	# Update cheque status
	if doc.cheque_book_leave_ref:
		cheque_doc = frappe.get_doc("Cheque Book Leave", doc.cheque_book_leave_ref)
		
		if status == "Unused":
			cheque_doc.status = "Unused"
			cheque_doc.party_type = ""
			cheque_doc.party = ""
			cheque_doc.paid_amount = ""
			cheque_doc.payment_entry = ""
			cheque_doc.date_used = ""
			
		elif status == "Cancelled":
			cheque_doc.status = "Cancelled"

		cheque_doc.save()

	# Allow cancel
	frappe.flags.allow_custom_cancel = True

	doc.cancel()
	
	if doc.workflow_state != "Cancelled":
		frappe.db.set_value(
			"Payment Entry",
			doc.name,
			"workflow_state",
			"Cancelled"
		)

	return True

# @frappe.whitelist()
# def download_invoices_zip(names, print_format=None, letterhead=None):
#     names = json.loads(names)
#     buf = io.BytesIO()
#     with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
#         for n in names:
#             frappe.has_permission("Sales Invoice", "print", n, throw=True)
#             html = frappe.get_print("Sales Invoice", n, print_format=print_format, letterhead=letterhead)
#             z.writestr(f"{n}.pdf", get_pdf(html))
#     frappe.local.response.filename = "sales_invoices.zip"
#     frappe.local.response.filecontent = buf.getvalue()
#     frappe.local.response.type = "download"

import io
import json
import zipfile

import frappe


@frappe.whitelist()
def download_invoices_zip(names, print_format=None, no_letterhead=0, letterhead=None, options=None):
    names = json.loads(names)
    pdf_options = json.loads(options) if options else {}
    no_letterhead = int(no_letterhead)

    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            pdf = frappe.get_print(
                "Sales Invoice",
                name,
                print_format,
                as_pdf=True,
                no_letterhead=no_letterhead,
                letterhead=None if no_letterhead else letterhead,
                pdf_options=pdf_options,
            )
            zf.writestr(f"{name}.pdf", pdf)

    frappe.response["filename"] = "GTA_Invoices.zip"
    frappe.response["filecontent"] = zip_buffer.getvalue()
    frappe.response["type"] = "download"