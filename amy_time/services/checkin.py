"""Optional bridge to HRMS' Employee Checkin."""

from __future__ import annotations

import frappe
from frappe.utils import cint

from amy_time.utils import get_settings


def sync_punch(punch) -> str | None:
	"""Create an Employee Checkin for an approved punch. Never raises: a sync problem must not
	stop an employee from punching."""
	if punch.employee_checkin or punch.status != "Approved":
		return punch.employee_checkin
	if not cint(get_settings().sync_employee_checkin):
		return None
	if not frappe.db.exists("DocType", "Employee Checkin"):  # HRMS not installed
		return None
	erp_employee = frappe.db.get_value("Amy Employee", punch.employee, "employee")
	if not erp_employee:
		return None

	savepoint = "amy_checkin_sync"
	frappe.db.savepoint(savepoint)
	try:
		checkin = frappe.get_doc(
			{
				"doctype": "Employee Checkin",
				"employee": erp_employee,
				"log_type": punch.log_type,
				"time": punch.punch_time,
				"device_id": "Amy Time",
			}
		)
		checkin.flags.ignore_permissions = True
		checkin.insert()
		frappe.db.set_value("Amy Punch", punch.name, "employee_checkin", checkin.name, update_modified=False)
		punch.employee_checkin = checkin.name
		return checkin.name
	except Exception:
		frappe.db.rollback(save_point=savepoint)
		frappe.log_error(title=f"Amy Time: Employee Checkin sync failed for {punch.name}")
		return None
