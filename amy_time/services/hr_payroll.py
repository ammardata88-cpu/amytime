"""Payroll: contracts, slip generation, approval side effects and the accounting entry.

The maths is in `payroll.py`; this module gathers the facts from the database and writes
the result. Nothing here posts to ERPNext accounts unless HR Settings says so."""

from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, today

from amy_time.services import daily, hr_leave
from amy_time.services import payroll as calc
from amy_time.services.money import r2
from amy_time.utils import get_hr_settings

ACTIVE = "Active"


# ---------------------------------------------------------------------------
# components & contracts
# ---------------------------------------------------------------------------
def ensure_component(name: str, kind: str) -> str:
	if not frappe.db.exists("Amy Salary Component", name):
		frappe.get_doc(
			{"doctype": "Amy Salary Component", "component_name": name, "type": kind,
			 "depends_on_payment_days": 0, "counts_for_eos": 0}
		).insert(ignore_permissions=True)
	return name


def component_flags() -> dict[str, dict]:
	rows = frappe.get_all(
		"Amy Salary Component",
		fields=["name", "type", "is_basic", "depends_on_payment_days", "insurable", "counts_for_eos"],
	)
	return {r.name: r for r in rows}


def contract_totals(doc) -> None:
	flags = component_flags()
	basic = total = 0.0
	for row in doc.lines:
		f = flags.get(row.component)
		if not f:
			frappe.throw(_("Unknown salary component {0}.").format(row.component))
		if f.type != "Earning":
			frappe.throw(_("Contract lines must be earnings; {0} is a deduction.").format(row.component))
		total += flt(row.amount)
		if cint(f.is_basic):
			basic += flt(row.amount)
	if not basic:
		frappe.throw(_("The contract needs a basic salary component (a component marked 'Basic Salary')."))
	if sum(1 for r in doc.lines if cint(flags[r.component].is_basic)) > 1:
		frappe.throw(_("Only one basic salary line is allowed."))
	doc.basic_salary, doc.total_salary = r2(basic), r2(total)


def fill_from_structure(doc, basic: float) -> None:
	"""Replace the contract lines by the structure's lines. Percentages use `basic`."""
	if not doc.salary_structure:
		frappe.throw(_("Choose a salary structure first."))
	flags = component_flags()
	structure = frappe.get_doc("Amy Salary Structure", doc.salary_structure)
	doc.set("lines", [])
	for row in structure.lines:
		if cint(flags[row.component].is_basic):
			doc.append("lines", {"component": row.component, "amount": flt(basic)})
	if not doc.lines:
		frappe.throw(_("The structure has no basic salary line."))
	for row in structure.lines:
		if cint(flags[row.component].is_basic):
			continue
		amount = flt(row.value) if row.amount_type == "Fixed" else flt(basic) * flt(row.value) / 100.0
		doc.append("lines", {"component": row.component, "amount": r2(amount)})


def activate_contract(doc) -> None:
	"""Make `doc` the single active contract of its employee and refresh the employee file."""
	for other in frappe.get_all(
		"Amy Employment Contract",
		filters={"employee": doc.employee, "status": ACTIVE, "name": ["!=", doc.name]}, fields=["name", "end_date"],
	):
		end = getdate(add_days(doc.start_date, -1))
		frappe.db.set_value(
			"Amy Employment Contract", other.name,
			{"status": "Ended", "end_date": min(end, getdate(other.end_date)) if other.end_date else end},
			update_modified=True,
		)
	refresh_employee_pay(doc.employee, doc)


def refresh_employee_pay(employee: str, contract=None) -> None:
	if contract is None:
		name = frappe.db.get_value(
			"Amy Employment Contract", {"employee": employee, "status": ACTIVE}, "name", order_by="start_date desc"
		)
		contract = frappe.get_doc("Amy Employment Contract", name) if name else None
	values = {"basic_salary": 0, "total_salary": 0, "current_contract": None}
	if contract and contract.status == ACTIVE:
		values = {"basic_salary": contract.basic_salary, "total_salary": contract.total_salary,
				  "current_contract": contract.name}
	frappe.db.set_value("Amy Employee", employee, values, update_modified=False)


def active_contract(employee: str, on_date) -> frappe._dict | None:
	"""The active contract in force on `on_date` (the latest one that started by then)."""
	name = frappe.db.get_value(
		"Amy Employment Contract",
		{"employee": employee, "status": ACTIVE, "start_date": ["<=", getdate(on_date)]},
		"name", order_by="start_date desc",
	)
	return frappe.get_doc("Amy Employment Contract", name) if name else None


# ---------------------------------------------------------------------------
# facts for one employee-month
# ---------------------------------------------------------------------------
def attendance_facts(employee: str, start, end, settings, refresh: bool = True,
					 joining=None, last_day=None) -> dict:
	start, end = getdate(start), getdate(end)
	if joining:
		start = max(start, getdate(joining))
	if last_day:
		end = min(end, getdate(last_day))
	last = min(end, getdate(add_days(today(), -1)))  # today is still open
	if last < start:
		return {"absent_days": 0.0, "late_minutes": 0, "early_leave_minutes": 0, "overtime_minutes": 0}
	if refresh:
		daily.rebuild_range(employee, start, last)
	rows = frappe.get_all(
		"Amy Daily Record",
		filters={"employee": employee, "date": ["between", [start, last]]},
		fields=["status", "late_minutes", "early_leave_minutes", "overtime_minutes"],
	)
	absent = sum(1 for r in rows if r.status == "Absent")
	if not cint(settings.exclude_incomplete):
		absent += sum(1 for r in rows if r.status == "Incomplete")
	if not cint(settings.deduct_absence):
		absent = 0
	return {
		"absent_days": float(absent),
		"late_minutes": sum(cint(r.late_minutes) for r in rows),
		"early_leave_minutes": sum(cint(r.early_leave_minutes) for r in rows),
		"overtime_minutes": sum(cint(r.overtime_minutes) for r in rows),
	}


def pending_adjustments(employee: str, start, end) -> dict:
	flags = component_flags()
	pen_days = pen_amount = 0.0
	penalties = []
	for p in frappe.get_all(
		"Amy Penalty",
		filters={"employee": employee, "status": "Approved", "applied_in_slip": ["is", "not set"],
				 "date": ["<=", end]},  # late approvals roll into the next payroll
		fields=["name", "penalty_type", "days", "amount"],
	):
		penalties.append(p.name)
		if p.penalty_type == "Days Deduction":
			pen_days += flt(p.days)
		elif p.penalty_type == "Fixed Amount":
			pen_amount += flt(p.amount)
	earnings, deductions, extras = [], [], []
	for a in frappe.get_all(
		"Amy Additional Salary",
		filters={"employee": employee, "status": "Approved", "applied_in_slip": ["is", "not set"],
				 "payroll_date": ["<=", end]},
		fields=["name", "component", "amount"],
	):
		extras.append(a.name)
		(earnings if flags.get(a.component, {}).get("type") == "Earning" else deductions).append(
			(a.component, flt(a.amount), a.name)
		)
	advances = []
	for adv in frappe.get_all(
		"Amy Employee Advance",
		filters={"employee": employee, "status": ["in", ["Approved", "Repaying"]],
				 "first_deduction": ["<=", end]},
		fields=["name", "installment_amount", "outstanding"],
	):
		due = min(flt(adv.installment_amount), flt(adv.outstanding))
		if due > 0:
			advances.append((adv.name, due))
	return {"penalty_days": pen_days, "penalty_amount": pen_amount, "penalties": penalties,
			"extra_earnings": earnings, "extra_deductions": deductions, "extras": extras, "advances": advances}


def rules_from_settings(settings) -> calc.PayrollRules:
	return calc.PayrollRules(
		days_in_month=cint(settings.days_in_month) or 30,
		hours_per_day=flt(settings.hours_per_day) or 8.0,
		overtime_multiplier=flt(settings.overtime_multiplier) or 1.5,
		gosi_apply_to_saudi_only=bool(cint(settings.gosi_saudi_only)),
		gosi_employee_rate=flt(settings.gosi_employee_rate),
		gosi_employer_rate=flt(settings.gosi_employer_rate),
		gosi_cap=flt(settings.gosi_cap) or 45000.0,
		late_policy=settings.late_policy or calc.LATE_NONE,
	)


# ---------------------------------------------------------------------------
# slip generation
# ---------------------------------------------------------------------------
def build_slip(employee: str, start, end, run: str | None = None, refresh: bool = True):
	"""Compute and (re)create the Draft slip. Raises if the slip is already approved."""
	start, end = getdate(start), getdate(end)
	emp = frappe.get_doc("Amy Employee", employee)
	existing = frappe.db.get_value(
		"Amy Salary Slip", {"employee": employee, "start_date": start, "end_date": end,
							"status": ["!=", "Cancelled"]}, ["name", "status"], as_dict=True,
	)
	if existing and existing.status != "Draft":
		frappe.throw(_("{0} already has an {1} salary slip for this period: {2}").format(
			emp.full_name, _(existing.status), existing.name))
	contract = active_contract(employee, end)
	if not contract:
		frappe.throw(_("{0} has no active employment contract.").format(emp.full_name))
	if not emp.date_of_joining:
		frappe.throw(_("{0} has no joining date.").format(emp.full_name))

	settings = get_hr_settings()
	flags = component_flags()
	lines = [
		calc.Line(
			r.component, calc.EARNING, flt(r.amount), bool(cint(flags[r.component].depends_on_payment_days)),
			bool(cint(flags[r.component].insurable)), is_basic=bool(cint(flags[r.component].is_basic)),
		)
		for r in contract.lines
	]
	last_day = emp.relieving_date if emp.employment_status == "Terminated" else None
	if cint(emp.allow_app):
		att = attendance_facts(employee, start, end, settings, refresh, emp.date_of_joining, last_day)
	else:  # HR-only employee: no punches to judge, so no attendance deductions
		att = {"absent_days": 0.0, "late_minutes": 0, "early_leave_minutes": 0, "overtime_minutes": 0}
	adj = pending_adjustments(employee, start, end)
	inp = calc.SlipInput(
		start=start, end=end, lines=lines, joining=getdate(emp.date_of_joining),
		last_day=getdate(last_day) if last_day else None, is_saudi=bool(cint(emp.is_saudi)),
		gosi_employee_rate=flt(emp.gosi_employee_rate) if emp.gosi_employee_rate not in (None, "", 0) else None,
		gosi_employer_rate=flt(emp.gosi_employer_rate) if emp.gosi_employer_rate not in (None, "", 0) else None,
		unpaid_leave_days=hr_leave.unpaid_equivalent_in_period(employee, start, end),
		penalty_days=adj["penalty_days"], penalty_amount=adj["penalty_amount"], advances=adj["advances"],
		extra_earnings=adj["extra_earnings"], extra_deductions=adj["extra_deductions"], **att,
	)
	res = calc.compute_slip(inp, rules_from_settings(settings))

	if existing:
		frappe.delete_doc("Amy Salary Slip", existing.name, ignore_permissions=True, force=True)
	slip = frappe.new_doc("Amy Salary Slip")
	slip.update(
		{
			"employee": employee, "start_date": start, "end_date": end, "payroll_run": run, "status": "Draft",
			"employed_days": res.employed_days, "absent_days": inp.absent_days,
			"unpaid_leave_days": inp.unpaid_leave_days, "late_minutes": inp.late_minutes,
			"early_leave_minutes": inp.early_leave_minutes, "overtime_minutes": inp.overtime_minutes,
			"gross_pay": res.gross, "total_deductions": res.total_deductions, "net_pay": res.net,
			"employer_gosi": res.employer_gosi, "bank_name": emp.bank_name, "iban": emp.iban,
			"warnings": "\n".join(res.warnings),
			"adjustment_refs": json.dumps({"penalties": adj["penalties"], "extras": adj["extras"]}),
		}
	)
	for ln in res.lines:
		slip.append(
			"lines",
			{"component": ln.component, "type": ln.type, "amount": ln.amount, "statistical": int(ln.statistical),
			 "category": ln.category, "reference_name": ln.reference, "note": ln.note},
		)
	slip.insert(ignore_permissions=True)
	return slip


def generate_run(run_name: str) -> dict:
	run = frappe.get_doc("Amy Payroll Run", run_name)
	if run.status not in ("Draft", "Slips Generated"):
		frappe.throw(_("Slips can only be generated while the run is a draft."))
	start, end = getdate(run.start_date), getdate(run.end_date)
	filters = {"date_of_joining": ["<=", end]}
	if run.department:
		filters["department"] = run.department
	created, failed = 0, []
	for emp in frappe.get_all("Amy Employee", filters=filters, fields=["name", "full_name", "employment_status",
																	  "relieving_date"]):
		if emp.employment_status == "Terminated" and emp.relieving_date and getdate(emp.relieving_date) < start:
			continue
		if frappe.db.exists("Amy Salary Slip", {"employee": emp.name, "start_date": start, "end_date": end,
											   "status": ["in", ["Approved", "Paid"]]}):
			continue
		try:
			frappe.db.savepoint("slip")
			build_slip(emp.name, start, end, run.name)
			created += 1
		except Exception as exc:
			frappe.db.rollback(save_point="slip")
			frappe.clear_messages()
			failed.append(f"{emp.full_name}: {exc}")
	run.reload()
	recompute_run(run)
	run.status = "Slips Generated"
	run.save(ignore_permissions=True)
	return {"created": created, "failed": failed}


def recompute_run(run) -> None:
	rows = frappe.get_all(
		"Amy Salary Slip", filters={"payroll_run": run.name, "status": ["!=", "Cancelled"]},
		fields=["gross_pay", "total_deductions", "net_pay", "employer_gosi"],
	)
	run.employees_count = len(rows)
	run.total_gross = r2(sum(flt(r.gross_pay) for r in rows))
	run.total_deductions = r2(sum(flt(r.total_deductions) for r in rows))
	run.total_net = r2(sum(flt(r.net_pay) for r in rows))
	run.total_employer_gosi = r2(sum(flt(r.employer_gosi) for r in rows))


# ---------------------------------------------------------------------------
# approval side effects
# ---------------------------------------------------------------------------
def _mark(doctype: str, names: list[str], slip: str | None) -> None:
	for name in names:
		frappe.db.set_value(doctype, name, "applied_in_slip", slip, update_modified=False)


def slip_approved(slip) -> None:
	"""Tie the one-off items to the slip and move the advances forward."""
	refs = json.loads(slip.adjustment_refs or "{}")
	_mark("Amy Penalty", refs.get("penalties", []), slip.name)
	_mark("Amy Additional Salary", refs.get("extras", []), slip.name)
	for line in slip.lines:
		if line.category == "advance" and line.reference_name:
			_apply_to_advance(line.reference_name, flt(line.amount))


def slip_reverted(slip) -> None:
	for doctype in ("Amy Penalty", "Amy Additional Salary"):
		for name in frappe.get_all(doctype, filters={"applied_in_slip": slip.name}, pluck="name"):
			_mark(doctype, [name], None)
	for line in slip.lines:
		if line.category == "advance" and line.reference_name:
			_apply_to_advance(line.reference_name, -flt(line.amount))


def _apply_to_advance(name: str, amount: float) -> None:
	adv = frappe.get_doc("Amy Employee Advance", name)
	adv.recovered = r2(max(flt(adv.recovered) + amount, 0))
	adv.refresh_outstanding()
	adv.save(ignore_permissions=True)


# ---------------------------------------------------------------------------
# accounting
# ---------------------------------------------------------------------------
def accrual_rows(run) -> dict[str, float]:
	"""Journal amounts by bucket for the approved slips of a run."""
	buckets = {"expense": 0.0, "net": 0.0, "gosi": 0.0, "advance": 0.0, "other": 0.0}
	for name in frappe.get_all("Amy Salary Slip", filters={"payroll_run": run.name, "status": ["in", ["Approved", "Paid"]]},
							   pluck="name"):
		slip = frappe.get_doc("Amy Salary Slip", name)
		attendance = sum(flt(ln.amount) for ln in slip.lines if ln.type == "Deduction" and ln.category == "attendance")
		buckets["expense"] += flt(slip.gross_pay) - attendance + flt(slip.employer_gosi)
		buckets["net"] += flt(slip.net_pay)
		buckets["gosi"] += flt(slip.employer_gosi) + sum(
			flt(ln.amount) for ln in slip.lines if ln.type == "Deduction" and ln.category == "gosi")
		buckets["advance"] += sum(flt(ln.amount) for ln in slip.lines if ln.category == "advance")
		buckets["other"] += sum(
			flt(ln.amount) for ln in slip.lines if ln.type == "Deduction" and ln.category in ("penalty", "other"))
	return {k: r2(v) for k, v in buckets.items()}


def post_accrual(run) -> str | None:
	settings = get_hr_settings()
	if not cint(settings.post_journal_entry):
		return None
	needed = ("company", "salary_expense_account", "payroll_payable_account")
	if any(not settings.get(f) for f in needed):
		frappe.throw(_("Set the company and the expense / payable accounts in HR Settings, or turn off journal entries."))
	b = accrual_rows(run)
	rows = [("salary_expense_account", b["expense"], 0), ("payroll_payable_account", 0, b["net"])]
	if b["gosi"]:
		if not settings.gosi_payable_account:
			frappe.throw(_("Set the social insurance payable account in HR Settings."))
		rows.append(("gosi_payable_account", 0, b["gosi"]))
	if b["advance"]:
		if not settings.advance_account:
			frappe.throw(_("Set the employee advances account in HR Settings."))
		rows.append(("advance_account", 0, b["advance"]))
	if b["other"]:
		if not settings.other_deductions_account:
			frappe.throw(_("Set the other deductions account in HR Settings."))
		rows.append(("other_deductions_account", 0, b["other"]))
	debit = sum(r[1] for r in rows)
	credit = sum(r[2] for r in rows)
	if abs(debit - credit) > 0.05:
		frappe.throw(_("The payroll entry does not balance (debit {0}, credit {1}).").format(debit, credit))
	je = frappe.new_doc("Journal Entry")
	je.company = settings.company
	je.posting_date = run.end_date
	je.voucher_type = "Journal Entry"
	je.user_remark = _("Payroll {0}").format(run.title)
	for field, dr, cr in rows:
		je.append("accounts", {"account": settings.get(field), "debit_in_account_currency": dr,
							   "credit_in_account_currency": cr, "cost_center": settings.cost_center})
	je.insert(ignore_permissions=True)
	return je.name


def make_run_title(year: int, month: int) -> str:
	return f"{year}-{int(month):02d}"


def set_run_period(run) -> None:
	year, month = cint(run.year), cint(run.month)
	if not 2000 <= year <= 2100 or not 1 <= month <= 12:
		frappe.throw(_("Choose a valid year and month."))
	start, end = calc.month_bounds(year, month)
	run.start_date, run.end_date = start, end
	run.title = make_run_title(year, month)
	if run.is_new() and frappe.db.exists(
		"Amy Payroll Run",
		{"start_date": start, "status": ["!=", "Cancelled"], "department": run.department or ["is", "not set"]},
	):
		frappe.throw(_("A payroll run for {0} already exists.").format(run.title))


def post_payment(run) -> str | None:
	"""Draft journal entry that settles the payroll payable from the salary bank account."""
	settings = get_hr_settings()
	if not cint(settings.post_journal_entry):
		return None
	if not settings.bank_account or not settings.payroll_payable_account or not settings.company:
		frappe.throw(_("Set the company, payable account and salary bank account in HR Settings."))
	net = accrual_rows(run)["net"]
	if not net:
		return None
	je = frappe.new_doc("Journal Entry")
	je.company = settings.company
	je.posting_date = run.payment_date or run.end_date
	je.voucher_type = "Bank Entry"
	je.user_remark = _("Payroll payment {0}").format(run.title)
	je.append("accounts", {"account": settings.payroll_payable_account, "debit_in_account_currency": net,
						   "cost_center": settings.cost_center})
	je.append("accounts", {"account": settings.bank_account, "credit_in_account_currency": net,
						   "cost_center": settings.cost_center})
	je.insert(ignore_permissions=True)
	return je.name
