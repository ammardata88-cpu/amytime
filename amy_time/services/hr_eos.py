"""End-of-service settlement: gathers the inputs and applies the result (maths in `eos.py`)."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from amy_time.services import eos, hr_leave, hr_payroll
from amy_time.services.money import r2
from amy_time.utils import get_hr_settings


def eos_wage(employee: str, on_date) -> float:
	"""Monthly wage for the award: the active contract's components flagged for end of service."""
	contract = hr_payroll.active_contract(employee, on_date)
	if not contract:
		return 0.0
	flags = hr_payroll.component_flags()
	return r2(sum(flt(r.amount) for r in contract.lines if cint(flags.get(r.component, {}).get("counts_for_eos"))))


def prepare(doc) -> None:
	"""Fill the defaults of a new settlement, then compute. Called from validate()."""
	emp = frappe.db.get_value("Amy Employee", doc.employee, ["date_of_joining", "full_name"], as_dict=True)
	if not emp.date_of_joining:
		frappe.throw(_("{0} has no joining date.").format(emp.full_name))
	doc.joining_date = emp.date_of_joining
	if getdate(doc.last_working_date) < getdate(doc.joining_date):
		frappe.throw(_("The last working day is before the joining date."))
	if doc.is_new():
		if not flt(doc.last_wage):
			doc.last_wage = eos_wage(doc.employee, doc.last_working_date)
		if not flt(doc.outstanding_advances):
			doc.outstanding_advances = r2(sum(flt(a) for a in frappe.get_all(
				"Amy Employee Advance", filters={"employee": doc.employee, "status": ["in", ["Approved", "Repaying"]]},
				pluck="outstanding")))
		if not flt(doc.unused_leave_days):
			leave_type = get_hr_settings().annual_leave_type
			doc.unused_leave_days = max(hr_leave.balance(doc.employee, leave_type), 0) if leave_type else 0
	if not flt(doc.last_wage):
		frappe.throw(_("The monthly wage for the award is missing: add an active contract or type it."))
	result = eos.compute_eos(
		getdate(doc.joining_date), getdate(doc.last_working_date), doc.reason, flt(doc.last_wage),
		flt(doc.unused_leave_days), flt(doc.other_dues), flt(doc.outstanding_advances), flt(doc.other_deductions),
		cint(get_hr_settings().days_in_month) or 30,
	)
	doc.service_days, doc.service_years = result.service_days, round(result.service_years, 2)
	doc.full_award, doc.applicable_fraction = result.full_award, round(result.fraction, 4)
	doc.eos_amount, doc.leave_encashment, doc.net_settlement = (
		result.eos_amount, result.leave_encashment, result.net_settlement)
	notes = list(result.notes)
	custody = frappe.db.count("Amy Custody Item", {"employee": doc.employee, "status": "Issued"})
	if custody:
		notes.append(_("{0} custody item(s) not returned yet").format(custody))
	doc.calculation_notes = "\n".join(notes)


def on_approved(doc) -> None:
	if cint(doc.terminate_employee):
		emp = frappe.get_doc("Amy Employee", doc.employee)
		emp.employment_status = "Terminated"
		emp.relieving_date = doc.last_working_date
		emp.status = "Inactive"  # on_update also revokes every live app session
		emp.save(ignore_permissions=True)
		hr_payroll.refresh_employee_pay(doc.employee)


def on_paid(doc) -> None:
	"""The advances were settled out of the final payment."""
	for name in frappe.get_all("Amy Employee Advance", filters={"employee": doc.employee,
							   "status": ["in", ["Approved", "Repaying"]]}, pluck="name"):
		adv = frappe.get_doc("Amy Employee Advance", name)
		adv.recovered = adv.amount
		adv.refresh_outstanding()
		adv.save(ignore_permissions=True)
