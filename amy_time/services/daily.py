"""Build / refresh "Amy Daily Record" documents from punches, shifts and approved requests."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import frappe
from frappe.utils import add_days, cint, date_diff, getdate, now_datetime

from amy_time.services import schedule
from amy_time.services.schedule import DayInput
from amy_time.utils import WEEKDAYS, get_settings, to_time

MAX_SYNC_DAYS = 31


# ---------------------------------------------------------------------------
# shift lookup
# ---------------------------------------------------------------------------
def _employee_plan(employee: str) -> str | None:
	plan = frappe.db.get_value("Amy Employee", employee, "shift_plan")
	return plan or get_settings().default_shift_plan or None


def get_day_config(employee: str, day: date, plan_name: str | None = None) -> dict:
	"""Effective shift for one employee-day: plan -> overridden by an approved Time Change."""
	day = getdate(day)
	plan_name = plan_name if plan_name is not None else _employee_plan(employee)
	cfg = {"plan": None, "is_off": False, "start": None, "end": None, "grace_in": 0, "grace_out": 0}

	if plan_name and frappe.db.exists("Amy Shift Plan", plan_name):
		plan = frappe.get_cached_doc("Amy Shift Plan", plan_name)
		cfg.update(plan=plan.name, grace_in=cint(plan.grace_in_minutes), grace_out=cint(plan.grace_out_minutes))
		if plan.days:
			weekday = WEEKDAYS[day.weekday()]
			row = next((r for r in plan.days if r.weekday == weekday), None)
			if row is None:  # a plan that lists working days: anything not listed is a day off
				cfg["is_off"] = True
			else:
				cfg["is_off"] = bool(cint(row.is_off))
				cfg["start"], cfg["end"] = to_time(row.start_time), to_time(row.end_time)

	change = frappe.db.get_value(
		"Amy Time Change",
		{"employee": employee, "status": "Approved", "from_date": ["<=", day], "to_date": [">=", day]},
		["is_off", "start_time", "end_time"],
		as_dict=True,
		order_by="modified desc",
	)
	if change:
		if cint(change.is_off):
			cfg["is_off"] = True
		elif change.start_time is not None and change.end_time is not None:
			cfg.update(is_off=False, start=to_time(change.start_time), end=to_time(change.end_time))
	return cfg


def attendance_date_for(employee: str, punch_time) -> date:
	"""Resolve which attendance day a punch belongs to (handles overnight shifts)."""
	punch_time = frappe.utils.get_datetime(punch_time)
	prev = punch_time.date() - timedelta(days=1)
	cfg = get_day_config(employee, prev)
	prev_end = None
	if not cfg["is_off"]:
		_s, e = schedule.shift_bounds(prev, cfg["start"], cfg["end"])
		if e is not None and e.date() > prev:  # only overnight shifts spill into the next day
			prev_end = e
	window = cint(get_settings().punch_window_hours) or 4
	return schedule.resolve_attendance_date(punch_time, prev_end, window)


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
def _norm(value):
	if isinstance(value, timedelta):
		return str(to_time(value))
	if value is None:
		return ""
	return str(value)


def build_daily_record(employee: str, day) -> str | None:
	"""Recompute one employee-day and upsert its Amy Daily Record. Returns the record name."""
	day = getdate(day)
	emp = frappe.db.get_value(
		"Amy Employee", employee,
		["name", "creation", "date_of_joining", "relieving_date", "employment_status"], as_dict=True,
	)
	if not emp:
		return None
	settings = get_settings()
	cfg = get_day_config(employee, day)
	# before the joining date / after the last working day there is nothing to attend
	if emp.date_of_joining and day < getdate(emp.date_of_joining):
		cfg["is_off"] = True
	if emp.employment_status == "Terminated" and emp.relieving_date and day > getdate(emp.relieving_date):
		cfg["is_off"] = True

	punch_rows = frappe.get_all(
		"Amy Punch",
		filters={"employee": employee, "attendance_date": day, "status": "Approved"},
		fields=["log_type", "punch_time"],
		order_by="punch_time asc",
	)
	punches = [(frappe.utils.get_datetime(p.punch_time), p.log_type) for p in punch_rows]

	on_leave = bool(
		frappe.db.exists(
			"Amy Leave Request",
			{"employee": employee, "status": "Approved", "from_date": ["<=", day], "to_date": [">=", day]},
		)
	)

	intervals = []
	for p in frappe.get_all(
		"Amy Leave Permission",
		filters={"employee": employee, "date": day, "status": "Approved"},
		fields=["from_time", "to_time"],
	):
		a, b = to_time(p.from_time), to_time(p.to_time)
		if a and b and b > a:
			intervals.append((datetime.combine(day, a), datetime.combine(day, b)))

	overtime = sum(
		cint(r.minutes)
		for r in frappe.get_all(
			"Amy Overtime Request",
			filters={"employee": employee, "date": day, "status": "Approved"},
			fields=["minutes"],
		)
	)
	justified = {
		r.justification_type
		for r in frappe.get_all(
			"Amy Justification",
			filters={"employee": employee, "date": day, "status": "Approved"},
			fields=["justification_type"],
		)
	}

	result = schedule.compute_day(
		DayInput(
			day=day,
			now=now_datetime(),
			is_off=cfg["is_off"],
			shift_start=cfg["start"],
			shift_end=cfg["end"],
			grace_in=cfg["grace_in"],
			grace_out=cfg["grace_out"],
			late_count_from=settings.late_count_from or schedule.COUNT_FROM_SHIFT_START,
			punches=punches,
			on_leave=on_leave,
			permissions=intervals,
			overtime_minutes=overtime,
			justified_late="Late" in justified,
			justified_early="Early Leave" in justified,
		)
	)

	name = frappe.db.get_value("Amy Daily Record", {"employee": employee, "date": day})

	# Don't create noise: no record for pre-employment days, or for days with nothing to say yet.
	if not name:
		if not punches and getdate(emp.creation) > day:
			return None
		if not result.status and not punches:
			return None

	values = {
		"weekday": WEEKDAYS[day.weekday()],
		"status": result.status,
		"shift_plan": cfg["plan"],
		"is_off_day": 1 if result.is_off_day else 0,
		"shift_start": cfg["start"] if not cfg["is_off"] else None,
		"shift_end": cfg["end"] if not cfg["is_off"] else None,
		"first_in": result.first_in,
		"last_out": result.last_out,
		"worked_hours": result.worked_hours,
		"late_minutes": result.late_minutes,
		"early_leave_minutes": result.early_leave_minutes,
		"permission_minutes": result.permission_minutes,
		"overtime_minutes": result.overtime_minutes,
		"punches_count": result.punches_count,
	}

	if name:
		doc = frappe.get_doc("Amy Daily Record", name)
		if all(_norm(doc.get(k)) == _norm(v) for k, v in values.items()):
			return name
		doc.update(values)
		doc.flags.ignore_permissions = True
		doc.save()
		return doc.name

	doc = frappe.get_doc({"doctype": "Amy Daily Record", "employee": employee, "date": day, **values})
	doc.flags.ignore_permissions = True
	doc.insert()
	return doc.name


def rebuild_range(employee: str, from_date, to_date) -> int:
	"""Rebuild every day in [from_date, to_date]. Returns the number of days processed."""
	start, end = getdate(from_date), getdate(to_date)
	if end < start:
		return 0
	count = 0
	for i in range(date_diff(end, start) + 1):
		build_daily_record(employee, add_days(start, i))
		count += 1
	return count


def rebuild_range_async(employee: str, from_date, to_date) -> None:
	"""Rebuild inline when small, otherwise hand off to a background worker."""
	if date_diff(to_date, from_date) + 1 <= MAX_SYNC_DAYS:
		rebuild_range(employee, from_date, to_date)
	else:
		frappe.enqueue(
			"amy_time.services.daily.rebuild_range",
			queue="long",
			timeout=3000,
			employee=employee,
			from_date=str(getdate(from_date)),
			to_date=str(getdate(to_date)),
			enqueue_after_commit=True,
		)


def build_for_all(day) -> int:
	"""Rebuild one day for every active employee (scheduler / manual)."""
	day = getdate(day)
	done = 0
	for employee in frappe.get_all("Amy Employee", filters={"status": "Active", "allow_app": 1}, pluck="name"):
		try:
			build_daily_record(employee, day)
			done += 1
		except Exception:
			frappe.log_error(title=f"Amy Time: daily build failed for {employee} on {day}")
		if done % 50 == 0:
			frappe.db.commit()  # nosemgrep - long background job
	return done
