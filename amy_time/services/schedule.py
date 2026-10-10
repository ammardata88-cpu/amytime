"""Attendance calculation engine (pure Python, no Frappe imports).

`compute_day` turns one employee-day's raw facts (approved punches, the shift, approved
leave / permissions / overtime / justifications) into the numbers stored in an
"Amy Daily Record". Everything that touches the database lives in `daily.py`; keeping
the maths here makes it easy to unit test.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

COUNT_FROM_SHIFT_START = "Shift Start"
COUNT_AFTER_GRACE = "After Grace"

PRESENT = "Present"
LATE = "Late"
INCOMPLETE = "Incomplete"
ABSENT = "Absent"
OFF_DAY = "Off Day"
ON_LEAVE = "On Leave"

Interval = tuple[datetime, datetime]


@dataclass
class DayInput:
	day: date
	now: datetime
	is_off: bool = False
	shift_start: time | None = None
	shift_end: time | None = None
	grace_in: int = 0
	grace_out: int = 0
	late_count_from: str = COUNT_FROM_SHIFT_START
	punches: list[tuple[datetime, str]] = field(default_factory=list)  # approved only: (time, "IN"|"OUT")
	on_leave: bool = False
	permissions: list[Interval] = field(default_factory=list)
	overtime_minutes: int = 0
	justified_late: bool = False
	justified_early: bool = False


@dataclass
class DayResult:
	status: str = ""
	first_in: datetime | None = None
	last_out: datetime | None = None
	worked_hours: float = 0.0
	late_minutes: int = 0
	early_leave_minutes: int = 0
	permission_minutes: int = 0
	overtime_minutes: int = 0
	punches_count: int = 0
	is_off_day: bool = False


def shift_bounds(day: date, start: time | None, end: time | None) -> tuple[datetime | None, datetime | None]:
	"""Absolute start/end datetimes of the shift that *begins* on `day`.

	An end earlier than the start means the shift runs overnight and ends the next day.
	A missing or zero-length shift returns (None, None).
	"""
	if start is None or end is None or start == end:
		return None, None
	s = datetime.combine(day, start)
	e = datetime.combine(day, end)
	if e <= s:
		e += timedelta(days=1)
	return s, e


def resolve_attendance_date(
	punch_time: datetime, prev_overnight_end: datetime | None, window_hours: float = 4
) -> date:
	"""Which attendance day does a punch belong to?

	If the previous day's shift ran overnight and the punch falls before it ended (plus a
	small window for people leaving a bit late), the punch belongs to the previous day.
	"""
	if prev_overnight_end is not None and punch_time <= prev_overnight_end + timedelta(hours=window_hours):
		return punch_time.date() - timedelta(days=1)
	return punch_time.date()


def _minutes(delta: timedelta) -> int:
	return int(delta.total_seconds() // 60)


def merge_intervals(intervals: list[Interval]) -> list[Interval]:
	cleaned = sorted((a, b) for a, b in intervals if b > a)
	merged: list[Interval] = []
	for a, b in cleaned:
		if merged and a <= merged[-1][1]:
			merged[-1] = (merged[-1][0], max(merged[-1][1], b))
		else:
			merged.append((a, b))
	return merged


def overlap_minutes(start: datetime, end: datetime, intervals: list[Interval]) -> int:
	"""Minutes of [start, end] covered by the union of `intervals`."""
	if end <= start:
		return 0
	total = timedelta()
	for a, b in merge_intervals(intervals):
		lo, hi = max(a, start), min(b, end)
		if hi > lo:
			total += hi - lo
	return _minutes(total)


def compute_day(inp: DayInput) -> DayResult:
	res = DayResult(is_off_day=bool(inp.is_off))
	punches = sorted(inp.punches, key=lambda p: p[0])
	res.punches_count = len(punches)

	# --- pair IN/OUT ---------------------------------------------------
	total = timedelta()
	open_in: datetime | None = None
	last_closed_out: datetime | None = None
	first_in = next((t for t, kind in punches if kind == "IN"), None)
	for t, kind in punches:
		if kind == "IN":
			if open_in is None:
				open_in = t
		elif open_in is not None:  # an OUT with no IN before it is ignored
			total += t - open_in
			last_closed_out = t
			open_in = None
	res.first_in = first_in
	res.last_out = last_closed_out
	res.worked_hours = round(total.total_seconds() / 3600, 2)
	incomplete = bool(punches) and (open_in is not None or first_in is None)

	# --- shift / permissions ------------------------------------------
	s, e = (None, None) if inp.is_off else shift_bounds(inp.day, inp.shift_start, inp.shift_end)
	perms = merge_intervals(inp.permissions)
	res.permission_minutes = sum(_minutes(b - a) for a, b in perms)
	res.overtime_minutes = max(0, int(inp.overtime_minutes or 0))
	from_start = inp.late_count_from != COUNT_AFTER_GRACE

	# --- lateness ------------------------------------------------------
	if s is not None and first_in is not None:
		grace_end = s + timedelta(minutes=max(0, inp.grace_in))
		if first_in > grace_end:
			point = s if from_start else grace_end
			raw = _minutes(first_in - point)
			late = max(0, raw - overlap_minutes(point, first_in, perms))
			res.late_minutes = 0 if inp.justified_late else late

	# --- early leave ---------------------------------------------------
	if e is not None and last_closed_out is not None and open_in is None:
		grace_start = e - timedelta(minutes=max(0, inp.grace_out))
		if last_closed_out < grace_start:
			point = e if from_start else grace_start
			raw = _minutes(point - last_closed_out)
			early = max(0, raw - overlap_minutes(last_closed_out, point, perms))
			res.early_leave_minutes = 0 if inp.justified_early else early

	# --- status --------------------------------------------------------
	today = inp.now.date()
	day_closed = (e is not None and inp.now >= e) or (e is None and inp.day < today)

	if inp.on_leave:
		res.status = ON_LEAVE
	elif inp.is_off:
		res.status = OFF_DAY
	elif not punches:
		res.status = ABSENT if day_closed else ""
	elif incomplete and day_closed:
		res.status = INCOMPLETE
	elif res.late_minutes > 0:
		res.status = LATE
	else:
		res.status = PRESENT
	return res
