"""Daily HR jobs: leave allocation, contract end, document-expiry alerts."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, today

from amy_time.services import hr_leave, hr_payroll
from amy_time.utils import get_hr_settings


def hr_manager_users() -> list[str]:
	users = frappe.get_all("Has Role", filters={"role": "HR Manager", "parenttype": "User"}, pluck="parent")
	enabled = frappe.get_all("User", filters={"name": ["in", users or [""]], "enabled": 1}, pluck="name")
	return [u for u in enabled if u not in ("Administrator", "Guest")]


def alert_hr(key: str, description: str, reference_type: str | None = None, reference_name: str | None = None) -> None:
	"""One open ToDo per HR manager per `key` (the key keeps the job idempotent)."""
	marker = f"[amy:{key}]"
	for user in hr_manager_users():
		if frappe.db.exists("ToDo", {"allocated_to": user, "status": "Open", "description": ["like", f"%{marker}%"]}):
			continue
		frappe.get_doc(
			{"doctype": "ToDo", "allocated_to": user, "description": f"{description} {marker}",
			 "reference_type": reference_type, "reference_name": reference_name, "priority": "Medium"}
		).insert(ignore_permissions=True)


def daily() -> None:
	for fn in (allocate_leave, end_contracts, expiry_alerts):
		try:
			fn()
		except Exception:
			frappe.log_error(title=f"Amy HR daily job failed: {fn.__name__}")


def allocate_leave() -> None:
	for name in frappe.get_all("Amy Employee", filters={"employment_status": ["!=", "Terminated"]}, pluck="name"):
		hr_leave.ensure_annual_allocation(name)


def end_contracts() -> None:
	for c in frappe.get_all("Amy Employment Contract", filters={"status": "Active", "end_date": ["<", today()]},
							fields=["name", "employee"]):
		frappe.db.set_value("Amy Employment Contract", c.name, "status", "Ended")
		hr_payroll.refresh_employee_pay(c.employee)


def expiry_alerts() -> None:
	horizon = add_days(today(), cint(get_hr_settings().expiry_alert_days) or 60)
	names = {e.name: e.full_name for e in frappe.get_all(
		"Amy Employee", filters={"employment_status": ["!=", "Terminated"]}, fields=["name", "full_name"])}

	def check(employee, what, date_value, key_suffix):
		if employee in names and date_value and getdate(date_value) <= getdate(horizon):
			when = _("expired on {0}").format(date_value) if getdate(date_value) < getdate(today()) \
				else _("expires on {0}").format(date_value)
			alert_hr(f"{employee}:{key_suffix}:{date_value}", f"{names[employee]}: {what} {when}",
					 "Amy Employee", employee)

	for e in frappe.get_all("Amy Employee", filters={"name": ["in", list(names) or [""]]},
							fields=["name", "id_expiry", "insurance_expiry", "probation_end"]):
		check(e.name, _("ID / residency"), e.id_expiry, "id")
		check(e.name, _("health insurance"), e.insurance_expiry, "ins")
		if e.probation_end and getdate(e.probation_end) >= getdate(today()):
			check(e.name, _("probation period"), e.probation_end, "prob")
	for d in frappe.get_all("Amy Employee Document", filters={"parenttype": "Amy Employee"},
							fields=["parent", "doc_type", "expiry_date"], parent_doctype="Amy Employee"):
		check(d.parent, _(d.doc_type), d.expiry_date, f"doc-{d.doc_type}")
	for c in frappe.get_all("Amy Employment Contract", filters={"status": "Active", "end_date": ["is", "set"]},
							fields=["employee", "end_date"]):
		check(c.employee, _("employment contract"), c.end_date, "contract")
