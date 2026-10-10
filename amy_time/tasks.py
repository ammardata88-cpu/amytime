"""Scheduled and background jobs."""

from __future__ import annotations

import frappe
from frappe.utils import add_days, date_diff, getdate, nowdate

from amy_time.services import daily


def refresh_today() -> None:
	"""Keep today's records current (absences appear once a shift has ended)."""
	frappe.enqueue(
		"amy_time.services.daily.build_for_all",
		queue="long",
		timeout=1800,
		job_id="amy_time_refresh_today",
		deduplicate=True,
		day=nowdate(),
	)


def finalize_yesterday() -> None:
	"""Close yesterday for everyone, including overnight shifts that ended this morning."""
	frappe.enqueue(
		"amy_time.services.daily.build_for_all",
		queue="long",
		timeout=3000,
		job_id="amy_time_finalize_yesterday",
		deduplicate=True,
		day=str(add_days(getdate(nowdate()), -1)),
	)


def rebuild_all(from_date: str, to_date: str) -> None:
	"""Rebuild a date range for every active employee (triggered from the desk)."""
	start, end = getdate(from_date), getdate(to_date)
	for i in range(date_diff(end, start) + 1):
		daily.build_for_all(add_days(start, i))
		frappe.db.commit()  # nosemgrep - background job, commit per day
