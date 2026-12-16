"""Install hooks."""

from __future__ import annotations

import frappe

from amy_time.seed import seed_hr

DEFAULT_PLAN = "Default Shift (Sun-Thu 08:00-16:00)"
HR_ROLES = ("HR Manager", "HR User")


def before_install() -> None:
	"""Our DocTypes grant permissions to the HR roles, so they must exist before DocTypes sync."""
	for role in HR_ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


def after_install() -> None:
	plan = _ensure_default_plan()
	settings = frappe.get_doc("Amy Time Settings")  # unsaved singles come back with field defaults
	if not settings.default_shift_plan:
		settings.default_shift_plan = plan
	settings.flags.ignore_permissions = True
	settings.save()
	seed_hr()
	frappe.db.commit()  # nosemgrep - install hook


def _ensure_default_plan() -> str:
	if frappe.db.exists("Amy Shift Plan", DEFAULT_PLAN):
		return DEFAULT_PLAN
	days = []
	for weekday in ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"):
		days.append({"weekday": weekday, "is_off": 0, "start_time": "08:00:00", "end_time": "16:00:00"})
	for weekday in ("Friday", "Saturday"):
		days.append({"weekday": weekday, "is_off": 1})
	doc = frappe.get_doc(
		{
			"doctype": "Amy Shift Plan",
			"plan_name": DEFAULT_PLAN,
			"is_active": 1,
			"grace_in_minutes": 10,
			"grace_out_minutes": 5,
			"days": days,
		}
	)
	doc.flags.ignore_permissions = True
	doc.insert()
	return doc.name
