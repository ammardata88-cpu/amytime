"""Monthly pay calculation (pure Python, no Frappe imports).

`compute_slip` turns one employee's contract lines plus the month's attendance facts into
salary-slip lines. The Frappe-bound collection of those facts lives in `hr_payroll.py`.

Conventions (matching Afal's rules):
* A month is 30 days for salary purposes; a part month is pro-rated by calendar days employed
  (capped at 30), exactly as Afal's salary structure does.
* Daily rate for absence / unpaid leave / late = payment-dependent earnings / 30.
* A penalty day = basic / 30. Overtime = basic / 30 / hours-per-day x multiplier x hours.
* Social insurance (GOSI): base = insurable components, capped; Saudi nationals only by default;
  the employer share is statistical (it is not deducted from the employee). When the company bears
  the employee's share too, nothing is deducted and the employer share becomes employer + employee.
* A component paid every N months (housing is often quarterly / annual) is paid only in the months
  it falls due, but counts at amount / N in the insurable base and the daily rate.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date

from amy_time.services.money import r2

EARNING = "Earning"
DEDUCTION = "Deduction"

LATE_NONE = "None"
LATE_PER_MINUTE = "Per Minute"


@dataclass
class Line:
	component: str
	type: str  # Earning | Deduction
	amount: float
	depends_on_payment_days: bool = False
	insurable: bool = False  # counts for the social-insurance base
	statistical: bool = False  # shown, never added to the totals
	is_basic: bool = False
	note: str = ""
	category: str = ""  # attendance | overtime | penalty | gosi | advance | other
	reference: str = ""
	period_months: int = 1  # 1 = paid monthly; 3 / 6 / 12 = paid in a lump sum every N months
	due: bool = True  # for periodic components: is this month a payment month?


@dataclass
class PayrollRules:
	days_in_month: int = 30
	hours_per_day: float = 8.0
	overtime_multiplier: float = 1.5
	gosi_apply_to_saudi_only: bool = True
	gosi_employee_rate: float = 9.75
	gosi_employer_rate: float = 11.75
	gosi_cap: float = 45000.0
	late_policy: str = LATE_NONE
	absence_label: str = "Absence Deduction"


@dataclass
class SlipInput:
	start: date
	end: date
	lines: list[Line]
	joining: date | None = None
	last_day: date | None = None
	is_saudi: bool = False
	gosi_employee_rate: float | None = None  # per-employee override
	gosi_employer_rate: float | None = None
	gosi_borne_by_company: bool = False
	absent_days: float = 0.0
	unpaid_leave_days: float = 0.0  # salary-days lost to unpaid / part-paid leave
	late_minutes: int = 0
	early_leave_minutes: int = 0
	overtime_minutes: int = 0
	penalty_days: float = 0.0
	penalty_amount: float = 0.0
	advances: list[tuple[str, float]] = field(default_factory=list)  # (advance name, installment)
	extra_earnings: list[tuple] = field(default_factory=list)  # (component, amount[, reference])
	extra_deductions: list[tuple] = field(default_factory=list)


@dataclass
class SlipResult:
	lines: list[Line]
	employed_days: int
	period_days: int
	payment_factor: float
	contribution_days: float
	gross: float
	total_deductions: float
	net: float
	employer_gosi: float
	basic: float
	daily_rate: float
	warnings: list[str]


def employed_days(start: date, end: date, joining: date | None, last_day: date | None) -> int:
	first = max(start, joining) if joining else start
	last = min(end, last_day) if last_day else end
	return max((last - first).days + 1, 0)


def compute_slip(inp: SlipInput, rules: PayrollRules | None = None) -> SlipResult:
	rules = rules or PayrollRules()
	warnings: list[str] = []
	period_days = (inp.end - inp.start).days + 1
	emp_days = employed_days(inp.start, inp.end, inp.joining, inp.last_day)
	if emp_days <= 0:
		raise ValueError("the employee was not employed during this period")
	full_month = emp_days == period_days
	basis = rules.days_in_month
	contribution_days = float(basis) if full_month else float(min(emp_days, basis))
	factor = contribution_days / basis

	out: list[Line] = []
	basic_full = 0.0
	dependent_full = 0.0
	insurable_full = 0.0
	for ln in inp.lines:
		months = max(int(ln.period_months or 1), 1)
		monthly_equivalent = ln.amount / months
		amount = ln.amount
		if ln.type == EARNING and not ln.statistical:
			if ln.is_basic:
				basic_full += monthly_equivalent
			if ln.depends_on_payment_days:
				dependent_full += monthly_equivalent
			if months > 1:
				amount = ln.amount if ln.due else 0.0  # lump sums are not pro-rated
			elif ln.depends_on_payment_days:
				amount = ln.amount * factor
		if ln.insurable and ln.type == EARNING:
			insurable_full += monthly_equivalent
		if amount == 0 and months > 1:
			continue  # not a payment month
		note = ln.note or ("pro-rated" if (ln.depends_on_payment_days and months == 1 and not full_month) else "")
		if months > 1 and amount:
			note = note or f"every {months} months"
		out.append(Line(ln.component, ln.type, r2(amount), ln.depends_on_payment_days, ln.insurable,
						ln.statistical, ln.is_basic, note, period_months=months, due=ln.due))

	daily = dependent_full / basis
	basic_daily = basic_full / basis

	def add(component: str, kind: str, amount: float, note: str = "", category: str = "",
			reference: str = "") -> None:
		amount = r2(amount)
		if amount:
			out.append(Line(component, kind, amount, note=note, category=category, reference=reference))

	# --- earnings --------------------------------------------------------------------------
	if inp.overtime_minutes > 0:
		hours = inp.overtime_minutes / 60.0
		add("Overtime", EARNING, basic_daily / rules.hours_per_day * rules.overtime_multiplier * hours,
			f"{hours:.2f} h x {rules.overtime_multiplier}", "overtime")
	for name, amount, *ref in inp.extra_earnings:
		add(name, EARNING, amount, category="other", reference=ref[0] if ref else "")

	# --- attendance deductions -----------------------------------------------------------------
	if inp.absent_days > 0:
		add(rules.absence_label, DEDUCTION, inp.absent_days * daily, f"{inp.absent_days:g} day(s)", "attendance")
	if inp.unpaid_leave_days > 0:
		add("Unpaid Leave Deduction", DEDUCTION, inp.unpaid_leave_days * daily,
			f"{inp.unpaid_leave_days:g} day(s)", "attendance")
	lost_minutes = inp.late_minutes + inp.early_leave_minutes
	if rules.late_policy == LATE_PER_MINUTE and lost_minutes > 0:
		add("Late Deduction", DEDUCTION, daily / (rules.hours_per_day * 60.0) * lost_minutes,
			f"{lost_minutes} min", "attendance")
	if inp.penalty_days > 0:
		add("Penalty Deduction", DEDUCTION, inp.penalty_days * basic_daily, f"{inp.penalty_days:g} day(s)",
			"penalty")
	if inp.penalty_amount > 0:
		add("Penalty Deduction", DEDUCTION, inp.penalty_amount, category="penalty")

	# --- social insurance -------------------------------------------------------------------------
	employer_gosi = 0.0
	if inp.is_saudi or not rules.gosi_apply_to_saudi_only:
		base = min(insurable_full, rules.gosi_cap)
		emp_rate = rules.gosi_employee_rate if inp.gosi_employee_rate is None else inp.gosi_employee_rate
		er_rate = rules.gosi_employer_rate if inp.gosi_employer_rate is None else inp.gosi_employer_rate
		days_factor = contribution_days / basis
		if inp.gosi_borne_by_company:
			er_rate += emp_rate  # the company pays both shares; the employee pays none
		elif base > 0 and emp_rate:
			add("Social Insurance (Employee Share)", DEDUCTION, base * emp_rate / 100.0 * days_factor,
				f"{emp_rate:g}% of {base:,.2f}", "gosi")
		if base > 0 and er_rate:
			employer_gosi = r2(base * er_rate / 100.0 * days_factor)
			out.append(Line("Social Insurance (Employer Share)", EARNING, employer_gosi, statistical=True,
							note=f"{er_rate:g}% of {base:,.2f}", category="gosi"))

	for name, amount, *ref in inp.extra_deductions:
		add(name, DEDUCTION, amount, category="other", reference=ref[0] if ref else "")
	for ref, amount in inp.advances:
		add("Advance Recovery", DEDUCTION, amount, f"advance {ref}", "advance", ref)

	gross = r2(sum(ln.amount for ln in out if ln.type == EARNING and not ln.statistical))
	deductions = r2(sum(ln.amount for ln in out if ln.type == DEDUCTION and not ln.statistical))
	net = r2(gross - deductions)
	if net < 0:
		warnings.append("net pay is negative: deductions exceed earnings")
	return SlipResult(out, emp_days, period_days, factor, contribution_days, gross, deductions, net,
					  employer_gosi, r2(basic_full), r2(daily), warnings)


def month_bounds(year: int, month: int) -> tuple[date, date]:
	return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
