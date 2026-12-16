"""End-of-service award (pure Python) following the Saudi Labour Law as Afal applies it.

* Art. 84: half a month's wage per year for the first 5 years, a full month per year after.
* Art. 85 (resignation): < 2 years nothing, 2-5 years 1/3, 5-10 years 2/3, 10+ years the full award.
* Art. 80 (dismissal): nothing.
* Contract end / termination by the employer / Art. 87 cases / retirement: the full award.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from amy_time.services.money import r2

TERMINATION = "Termination / Contract End"
RESIGNATION = "Resignation"
DISMISSAL = "Dismissal (Art. 80)"
RETIREMENT = "Retirement / Force Majeure / Special Case"
REASONS = (TERMINATION, RESIGNATION, DISMISSAL, RETIREMENT)

DAYS_PER_YEAR = 365.0


def service_days(joining: date, last_day: date) -> int:
	"""Inclusive number of service days."""
	if last_day < joining:
		raise ValueError("last working day is before the joining date")
	return (last_day - joining).days + 1


def service_years(joining: date, last_day: date) -> float:
	return service_days(joining, last_day) / DAYS_PER_YEAR


def full_award(wage: float, years: float) -> float:
	first = min(years, 5.0)
	rest = max(years - 5.0, 0.0)
	return wage * 0.5 * first + wage * rest


def applicable_fraction(reason: str, years: float) -> float:
	if reason not in REASONS:
		raise ValueError(f"unknown reason {reason!r}")
	if reason == DISMISSAL:
		return 0.0
	if reason != RESIGNATION:
		return 1.0
	if years < 2:
		return 0.0
	if years < 5:
		return 1 / 3
	if years < 10:
		return 2 / 3
	return 1.0


@dataclass
class EosResult:
	service_days: int
	service_years: float
	last_wage: float
	full_award: float
	fraction: float
	eos_amount: float
	leave_encashment: float
	net_settlement: float
	notes: list[str]


def compute_eos(
	joining: date,
	last_day: date,
	reason: str,
	wage: float,
	unused_leave_days: float = 0.0,
	other_dues: float = 0.0,
	outstanding_advances: float = 0.0,
	other_deductions: float = 0.0,
	days_in_month: int = 30,
) -> EosResult:
	"""`wage` = last basic + housing + transport + fixed allowances (monthly)."""
	days = service_days(joining, last_day)
	years = days / DAYS_PER_YEAR
	award = full_award(wage, years)
	fraction = applicable_fraction(reason, years)
	eos = award * fraction
	encash = max(unused_leave_days, 0.0) * wage / days_in_month
	net = eos + encash + other_dues - outstanding_advances - other_deductions
	notes = [f"service {years:.2f} years", f"full award {r2(award):,.2f}", f"fraction {fraction:.4f}"]
	if net < 0:
		notes.append("deductions exceed the dues: the employee owes the company")
	return EosResult(days, years, r2(wage), r2(award), fraction, r2(eos), r2(encash), r2(net), notes)
