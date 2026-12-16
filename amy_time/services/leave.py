"""Leave rules (pure Python): entitlement, day counting, sick-leave pay tiers, balances."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


def annual_entitlement(years_of_service: float, short: float = 21.0, long: float = 30.0,
					   threshold_years: float = 5.0) -> float:
	"""21 days a year below five years of service, 30 from five years on (Saudi Labour Law Art. 109)."""
	return long if years_of_service >= threshold_years else short


def count_leave_days(
	start: date,
	end: date,
	off_weekdays: set[int] | frozenset[int] = frozenset(),
	holidays: set[date] | frozenset[date] = frozenset(),
	include_holidays: bool = False,
) -> float:
	"""Days charged against the balance. `off_weekdays` use Python's Monday=0.

	include_holidays=True counts every calendar day (sick, maternity, ... leaves).
	Otherwise weekly days off and public holidays inside the range are free."""
	if end < start:
		raise ValueError("end before start")
	total = 0
	day = start
	while day <= end:
		if include_holidays or (day.weekday() not in off_weekdays and day not in holidays):
			total += 1
		day += timedelta(days=1)
	return float(total)


@dataclass(frozen=True)
class Tier:
	"""Pay level for leave days number `from_day`..`to_day` (1-based, to_day 0 = open ended)."""

	from_day: int
	to_day: int
	pay_percent: float


def pay_split(prior_days: float, days: float, tiers: list[Tier], default_percent: float = 100.0
			  ) -> list[tuple[float, float]]:
	"""Split `days` taken after `prior_days` already used in the same period into
	[(pay_percent, days), ...]. Without tiers everything is paid at `default_percent`."""
	if days <= 0:
		return []
	if not tiers:
		return [(default_percent, days)]
	out: list[tuple[float, float]] = []
	remaining = days
	cursor = prior_days
	for tier in sorted(tiers, key=lambda t: t.from_day):
		if remaining <= 0:
			break
		low = tier.from_day - 1
		high = tier.to_day if tier.to_day else float("inf")
		if cursor >= high:
			continue
		start = max(cursor, low)
		take = min(high - start, remaining)
		if take > 0:
			out.append((tier.pay_percent, take))
			remaining -= take
			cursor = start + take
	if remaining > 0:  # beyond the last tier: unpaid
		out.append((0.0, remaining))
	return out


def unpaid_equivalent(split: list[tuple[float, float]]) -> float:
	"""Days of salary lost: a 75 %-paid day loses a quarter of a day."""
	return sum(days * (100.0 - pct) / 100.0 for pct, days in split)


def exit_reentry_visa_fee(days: int, visa_type: str, persons: int = 1) -> tuple[int, float]:
	"""Months charged and total fee, per Afal's schedule.

	Single: 200 for the first 2 months, +100 per extra month.
	Multiple: 500 for the first 3 months, +200 per extra month."""
	months = max((days + 29) // 30, 1)
	if visa_type == "Single":
		months = max(months, 2)
		per_person = 200.0 + 100.0 * (months - 2)
	elif visa_type == "Multiple":
		months = max(months, 3)
		per_person = 500.0 + 200.0 * (months - 3)
	else:
		raise ValueError("visa type must be Single or Multiple")
	return months, per_person * max(persons, 1)


def balance(entries: list[float]) -> float:
	return round(sum(entries), 4)
