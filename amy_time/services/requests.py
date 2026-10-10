"""Shared behaviour for the approval-style request doctypes (leave, permission, overtime, ...)."""

from __future__ import annotations

from datetime import datetime

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from amy_time.services import daily
from amy_time.utils import notify_employee, to_time


def status_just_changed(doc) -> bool:
	return doc.is_new() or doc.has_value_changed("status")


def stamp_review(doc) -> None:
	"""Record who approved / rejected (called from before_save)."""
	if doc.get("status") in ("Approved", "Rejected") and status_just_changed(doc):
		if doc.meta.has_field("approved_by"):
			doc.approved_by = frappe.session.user


def notify_review(doc, what: str) -> None:
	"""Tell the employee when HR reviews their request (called from on_update).

	`what` is the lower-case noun for the request, e.g. _("leave")."""
	if doc.status not in ("Approved", "Rejected") or doc.flags.get("amy_notified"):
		return
	before = doc.get_doc_before_save()
	if before is not None and before.status == doc.status:
		return
	doc.flags.amy_notified = True
	approved = doc.status == "Approved"
	title = (_("{0} request approved") if approved else _("{0} request rejected")).format(what.capitalize())
	message = (_("Your {0} request was approved.") if approved else _("Your {0} request was rejected.")).format(what)
	notify_employee(doc.employee, title, message)


def rebuild_day(doc, day) -> None:
	if doc.employee and day:
		daily.build_daily_record(doc.employee, getdate(day))


def create_manual_punch(doc, log_type: str) -> None:
	"""Turn an approved Attendance / Checkout request into a real punch."""
	if doc.get("punch") or doc.status != "Approved":
		return
	moment = datetime.combine(getdate(doc.date), to_time(doc.time))
	punch = frappe.get_doc(
		{
			"doctype": "Amy Punch",
			"employee": doc.employee,
			"log_type": log_type,
			"punch_time": moment,
			"status": "Approved",
			"source": "Request",
			"note": doc.reason,
		}
	)
	punch.flags.ignore_permissions = True
	punch.insert()
	doc.db_set("punch", punch.name, update_modified=False)


def validate_not_future(date_value, label: str) -> None:
	if getdate(date_value) > getdate(nowdate()):
		frappe.throw(_("{0} cannot be in the future.").format(label))
