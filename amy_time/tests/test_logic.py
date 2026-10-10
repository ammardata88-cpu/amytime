"""Unit tests for the pure-Python core. They need neither Frappe nor a database:

    python -m unittest amy_time.tests.test_logic -v
"""

import json
import math
import unittest
from datetime import date, datetime, time, timedelta

from amy_time.services import face, geo, schedule, security
from amy_time.services.schedule import DayInput, compute_day


def dt(h, m=0, day=date(2026, 10, 11)):
	return datetime.combine(day, time(h, m))


NOW_NEXT_DAY = datetime(2026, 10, 12, 9, 0)  # the day under test is closed


def base(**kw):
	args = dict(
		day=date(2026, 10, 11),
		now=NOW_NEXT_DAY,
		shift_start=time(8, 0),
		shift_end=time(16, 0),
		grace_in=10,
		grace_out=5,
	)
	args.update(kw)
	return DayInput(**args)


class GeoTests(unittest.TestCase):
	def test_haversine_known_distance(self):
		# Jeddah -> Riyadh is ~846 km as the crow flies
		d = geo.haversine_m(21.5433, 39.1728, 24.7136, 46.6753)
		self.assertAlmostEqual(d / 1000, 846, delta=10)

	def test_same_point_is_zero(self):
		self.assertAlmostEqual(geo.haversine_m(21.5, 39.2, 21.5, 39.2), 0, places=3)

	def test_hundred_metres(self):
		# ~0.0009 degrees of latitude ≈ 100 m
		d = geo.haversine_m(21.5000, 39.2, 21.5009, 39.2)
		self.assertAlmostEqual(d, 100, delta=1)

	def test_valid_coordinates(self):
		self.assertTrue(geo.valid_coordinates(21.5, 39.2))
		self.assertFalse(geo.valid_coordinates(0, 0))
		self.assertFalse(geo.valid_coordinates(91, 10))
		self.assertFalse(geo.valid_coordinates("x", 10))
		self.assertFalse(geo.valid_coordinates(float("nan"), 10))
		self.assertFalse(geo.valid_coordinates(None, None))

	def test_nearest_place_inside_and_outside(self):
		hq = geo.Place("HQ", 21.5000, 39.2000, 150)
		branch = geo.Place("Branch", 21.6000, 39.3000, 150)
		inside = geo.nearest_place(21.5005, 39.2000, [hq, branch])
		self.assertTrue(inside.inside)
		self.assertEqual(inside.place.name, "HQ")
		outside = geo.nearest_place(21.5100, 39.2000, [hq, branch])
		self.assertFalse(outside.inside)
		self.assertEqual(outside.place.name, "HQ")
		self.assertGreater(outside.distance_m, 150)

	def test_nearest_place_empty(self):
		r = geo.nearest_place(21.5, 39.2, [])
		self.assertIsNone(r.place)
		self.assertFalse(r.inside)


class FaceTests(unittest.TestCase):
	def vec(self, v=0.1):
		return [v] * 128

	def test_parse_list_and_json(self):
		self.assertEqual(len(face.parse_descriptor(self.vec())), 128)
		self.assertEqual(len(face.parse_descriptor(json.dumps(self.vec()))), 128)

	def test_parse_object_form(self):
		obj = {str(i): 0.01 * (i % 5) for i in range(128)}
		self.assertEqual(len(face.parse_descriptor(obj)), 128)

	def test_parse_rejects_bad_input(self):
		for bad in (None, "", "not json", [1, 2, 3], ["a"] * 128, [True] * 128,
					[float("nan")] * 128, [99.0] * 128):
			with self.assertRaises(face.InvalidDescriptor):
				face.parse_descriptor(bad)

	def test_distance(self):
		a, b = self.vec(0.0), self.vec(0.1)
		self.assertAlmostEqual(face.distance(a, a), 0.0)
		self.assertAlmostEqual(face.distance(a, b), math.sqrt(128 * 0.01), places=6)

	def test_closest(self):
		cand = self.vec(0.1)
		gallery = [("far", self.vec(0.5)), ("near", self.vec(0.11)), ("bad", [1.0, 2.0])]
		name, d = face.closest(cand, gallery)
		self.assertEqual(name, "near")
		self.assertLess(d, 0.2)
		self.assertEqual(face.closest(cand, []), (None, math.inf))


class SecurityTests(unittest.TestCase):
	def test_password_roundtrip(self):
		h = security.hash_password("Sup3rSecret")
		self.assertTrue(security.verify_password("Sup3rSecret", h))
		self.assertFalse(security.verify_password("wrong", h))
		self.assertFalse(security.verify_password("Sup3rSecret", None))
		self.assertFalse(security.verify_password("Sup3rSecret", "garbage"))

	def test_hash_is_salted(self):
		self.assertNotEqual(security.hash_password("abc12345"), security.hash_password("abc12345"))

	def test_password_policy(self):
		self.assertEqual(security.password_problem("short1"), "password_too_short")
		self.assertEqual(security.password_problem("12345678"), "password_too_simple")
		self.assertEqual(security.password_problem("abcdefgh"), "password_too_simple")
		self.assertIsNone(security.password_problem("abcd1234"))

	def test_tokens(self):
		t1, t2 = security.new_token(), security.new_token()
		self.assertNotEqual(t1, t2)
		self.assertEqual(security.token_digest(t1), security.token_digest(t1))
		self.assertNotEqual(security.token_digest(t1), t1)
		code = security.new_activation_code()
		self.assertEqual(len(code), 6)
		self.assertTrue(code.isdigit())


class ScheduleTests(unittest.TestCase):
	def test_on_time_full_day(self):
		r = compute_day(base(punches=[(dt(7, 55), "IN"), (dt(16, 5), "OUT")]))
		self.assertEqual(r.status, "Present")
		self.assertEqual(r.late_minutes, 0)
		self.assertEqual(r.early_leave_minutes, 0)
		self.assertEqual(r.worked_hours, 8.17)
		self.assertEqual(r.first_in, dt(7, 55))
		self.assertEqual(r.last_out, dt(16, 5))

	def test_within_grace_is_not_late(self):
		r = compute_day(base(punches=[(dt(8, 10), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.late_minutes, 0)
		self.assertEqual(r.status, "Present")

	def test_late_counted_from_shift_start(self):
		r = compute_day(base(punches=[(dt(8, 25), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.late_minutes, 25)
		self.assertEqual(r.status, "Late")

	def test_late_counted_after_grace(self):
		r = compute_day(base(late_count_from="After Grace",
							 punches=[(dt(8, 25), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.late_minutes, 15)

	def test_early_leave(self):
		r = compute_day(base(punches=[(dt(8, 0), "IN"), (dt(15, 30), "OUT")]))
		self.assertEqual(r.early_leave_minutes, 30)
		self.assertEqual(r.status, "Present")

	def test_early_leave_within_grace(self):
		r = compute_day(base(punches=[(dt(8, 0), "IN"), (dt(15, 56), "OUT")]))
		self.assertEqual(r.early_leave_minutes, 0)

	def test_permission_excuses_lateness(self):
		# employee had an approved permission 08:00-09:00 and arrived at 09:00
		r = compute_day(base(permissions=[(dt(8, 0), dt(9, 0))],
							 punches=[(dt(9, 0), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.permission_minutes, 60)
		self.assertEqual(r.late_minutes, 0)
		self.assertEqual(r.status, "Present")

	def test_partial_permission_reduces_lateness(self):
		r = compute_day(base(permissions=[(dt(8, 0), dt(8, 30))],
							 punches=[(dt(9, 0), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.late_minutes, 30)

	def test_overlapping_permissions_not_double_counted(self):
		r = compute_day(base(permissions=[(dt(8, 0), dt(9, 0)), (dt(8, 30), dt(9, 30))],
							 punches=[(dt(9, 30), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.permission_minutes, 90)
		self.assertEqual(r.late_minutes, 0)

	def test_justified_late(self):
		r = compute_day(base(justified_late=True, punches=[(dt(9, 0), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.late_minutes, 0)
		self.assertEqual(r.status, "Present")

	def test_absent_when_day_closed_and_no_punches(self):
		self.assertEqual(compute_day(base()).status, "Absent")

	def test_blank_while_shift_still_running(self):
		r = compute_day(base(now=dt(10, 0)))
		self.assertEqual(r.status, "")

	def test_absent_once_todays_shift_has_ended(self):
		self.assertEqual(compute_day(base(now=dt(17, 0))).status, "Absent")

	def test_off_day_and_leave_take_priority(self):
		self.assertEqual(compute_day(base(is_off=True)).status, "Off Day")
		self.assertEqual(compute_day(base(on_leave=True)).status, "On Leave")
		self.assertEqual(compute_day(base(on_leave=True, is_off=True)).status, "On Leave")

	def test_off_day_with_punches_has_no_lateness(self):
		r = compute_day(base(is_off=True, punches=[(dt(11, 0), "IN"), (dt(13, 0), "OUT")]))
		self.assertEqual(r.status, "Off Day")
		self.assertEqual(r.late_minutes, 0)
		self.assertEqual(r.worked_hours, 2.0)

	def test_incomplete_when_no_checkout_and_day_closed(self):
		r = compute_day(base(punches=[(dt(8, 0), "IN")]))
		self.assertEqual(r.status, "Incomplete")
		self.assertIsNone(r.last_out)
		self.assertEqual(r.worked_hours, 0)

	def test_open_shift_today_is_present_not_incomplete(self):
		r = compute_day(base(now=dt(12, 0), punches=[(dt(8, 0), "IN")]))
		self.assertEqual(r.status, "Present")

	def test_only_out_punch_is_incomplete(self):
		r = compute_day(base(punches=[(dt(16, 0), "OUT")]))
		self.assertEqual(r.status, "Incomplete")
		self.assertIsNone(r.first_in)

	def test_multiple_in_out_pairs_sum_worked_time(self):
		r = compute_day(base(punches=[(dt(8, 0), "IN"), (dt(12, 0), "OUT"),
									  (dt(13, 0), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.worked_hours, 7.0)
		self.assertEqual(r.first_in, dt(8, 0))
		self.assertEqual(r.last_out, dt(16, 0))
		self.assertEqual(r.punches_count, 4)

	def test_duplicate_in_does_not_double_count(self):
		r = compute_day(base(punches=[(dt(8, 0), "IN"), (dt(8, 1), "IN"), (dt(16, 0), "OUT")]))
		self.assertEqual(r.worked_hours, 8.0)

	def test_unsorted_input(self):
		r = compute_day(base(punches=[(dt(16, 0), "OUT"), (dt(8, 0), "IN")]))
		self.assertEqual(r.worked_hours, 8.0)

	def test_overtime_passthrough_and_floor(self):
		self.assertEqual(compute_day(base(overtime_minutes=90)).overtime_minutes, 90)
		self.assertEqual(compute_day(base(overtime_minutes=-5)).overtime_minutes, 0)

	def test_no_shift_defined_never_late(self):
		r = compute_day(base(shift_start=None, shift_end=None,
							 punches=[(dt(11, 0), "IN"), (dt(15, 0), "OUT")]))
		self.assertEqual(r.late_minutes, 0)
		self.assertEqual(r.status, "Present")

	def test_overnight_shift(self):
		day = date(2026, 10, 11)
		inp = DayInput(day=day, now=datetime(2026, 10, 12, 12, 0), shift_start=time(22, 0),
					   shift_end=time(6, 0), grace_in=10, grace_out=5,
					   punches=[(datetime(2026, 10, 11, 22, 20), "IN"), (datetime(2026, 10, 12, 6, 0), "OUT")])
		r = compute_day(inp)
		self.assertEqual(r.late_minutes, 20)
		self.assertEqual(r.status, "Late")
		self.assertEqual(r.worked_hours, 7.67)

	def test_overnight_not_absent_before_it_ends(self):
		inp = DayInput(day=date(2026, 10, 11), now=datetime(2026, 10, 12, 1, 0), shift_start=time(22, 0),
					   shift_end=time(6, 0))
		self.assertEqual(compute_day(inp).status, "")


class ShiftBoundsTests(unittest.TestCase):
	def test_normal(self):
		s, e = schedule.shift_bounds(date(2026, 10, 11), time(8), time(16))
		self.assertEqual(e - s, timedelta(hours=8))

	def test_overnight(self):
		s, e = schedule.shift_bounds(date(2026, 10, 11), time(22), time(6))
		self.assertEqual(e, datetime(2026, 10, 12, 6, 0))

	def test_missing_or_zero_length(self):
		self.assertEqual(schedule.shift_bounds(date(2026, 10, 11), None, time(6)), (None, None))
		self.assertEqual(schedule.shift_bounds(date(2026, 10, 11), time(8), time(8)), (None, None))


class AttendanceDateTests(unittest.TestCase):
	def test_regular_punch_keeps_its_date(self):
		self.assertEqual(schedule.resolve_attendance_date(datetime(2026, 10, 12, 8, 0), None),
						 date(2026, 10, 12))

	def test_morning_checkout_of_overnight_shift_belongs_to_previous_day(self):
		prev_end = datetime(2026, 10, 12, 6, 0)
		self.assertEqual(schedule.resolve_attendance_date(datetime(2026, 10, 12, 6, 5), prev_end),
						 date(2026, 10, 11))

	def test_within_window_after_end(self):
		prev_end = datetime(2026, 10, 12, 6, 0)
		self.assertEqual(schedule.resolve_attendance_date(datetime(2026, 10, 12, 9, 30), prev_end, 4),
						 date(2026, 10, 11))

	def test_after_window_is_a_new_day(self):
		prev_end = datetime(2026, 10, 12, 6, 0)
		self.assertEqual(schedule.resolve_attendance_date(datetime(2026, 10, 12, 10, 30), prev_end, 4),
						 date(2026, 10, 12))


class OverlapTests(unittest.TestCase):
	def test_overlap(self):
		iv = [(dt(8), dt(9)), (dt(8, 30), dt(10))]
		self.assertEqual(schedule.overlap_minutes(dt(7), dt(9, 30), iv), 90)
		self.assertEqual(schedule.overlap_minutes(dt(11), dt(12), iv), 0)
		self.assertEqual(schedule.overlap_minutes(dt(9), dt(8), iv), 0)


if __name__ == "__main__":
	unittest.main()
