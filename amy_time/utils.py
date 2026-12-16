"""Shared helpers that need Frappe."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, get_time

SETTINGS = "Amy Time Settings"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def get_hr_settings():
	return frappe.get_cached_doc("Amy HR Settings")


def get_settings():
	return frappe.get_cached_doc(SETTINGS)


def to_time(value):
	"""Frappe hands Time values back as str, timedelta or time. 00:00 is falsy as a
	timedelta, so test explicitly for emptiness instead of truthiness."""
	if value is None or value == "":
		return None
	return get_time(value)


def fill_employee_info(doc) -> None:
	"""Denormalise name / department from the Amy Employee onto `doc`."""
	if not doc.get("employee"):
		return
	emp = frappe.db.get_value("Amy Employee", doc.employee, ["full_name", "department"], as_dict=True)
	if not emp:
		return
	if doc.meta.has_field("employee_name"):
		doc.employee_name = emp.full_name
	if doc.meta.has_field("department"):
		doc.department = emp.department


def notify_employee(employee: str, title: str, message: str) -> None:
	"""Post an in-app notification visible only to one employee."""
	try:
		frappe.get_doc(
			{
				"doctype": "Amy Notification",
				"title": title[:140],
				"message": message,
				"target": "Employee",
				"employee": employee,
				"is_active": 1,
			}
		).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(title="Amy Time: notify_employee failed")


def require_roles(*roles: str) -> None:
	allowed = roles or ("HR Manager", "HR User", "System Manager")
	if not set(allowed) & set(frappe.get_roles()):
		frappe.throw(_("You are not permitted to do this."), frappe.PermissionError)


def is_true(value) -> bool:
	return bool(cint(value))
