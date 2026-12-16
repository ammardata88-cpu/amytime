"""Unit tests for the HR maths (leave, payroll, end of service). No Frappe needed:

    python -m unittest amy_time.tests.test_hr -v
"""

import unittest
from datetime import date, timedelta

from amy_time.services import eos, leave
from amy_time.services.money import r2
from amy_time.services.payroll import (
	EARNING,
	LATE_PER_MINUTE,
	Line,
	PayrollRules,
	SlipInput,
	compute_slip,
	month_bounds,
)

SEP = month_bounds(2026, 9)
RULES = PayrollRules(gosi_employer_rate=11.25)  # Afal's configured employer share


def contract(basic=7000.0, housing=1750.0, transport=500.0, other=0.0):
	lines = [
		Line("Basic Salary", EARNING, basic, True, True, is_basic=True),
		Line("Housing Allowance", EARNING, housing, True, True),
		Line("Transportation Allowance", EARNING, transport, True, False),
	]
	if other:
		lines.append(Line("Other Allowances", EARNING, other, True, False))
	return lines


def by_name(res, name, kind=None):
	return [last for last in res.lines if last.component == name and (kind is None or last.type == kind)]


class Money(unittest.TestCase):
	def test_half_up(self):
		self.assertEqual(r2(853.125), 853.13)
		self.assertEqual(r2(0.125 * 7), 0.88)
		self.assertEqual(r2(None), 0.0)


class Payroll(unittest.TestCase):
	def slip(self, **kw):
		lines = kw.pop("lines", contract())
		return compute_slip(SlipInput(SEP[0], SEP[1], lines, **kw), RULES)

	def test_plain_month_non_saudi(self):
		res = self.slip(is_saudi=False)
		self.assertEqual(res.gross, 9250.0)
		self.assertEqual(res.total_deductions, 0.0)
		self.assertEqual(res.net, 9250.0)
		self.assertFalse(by_name(res, "Social Insurance (Employee Share)"))

	def test_gosi_saudi_matches_afal_percentages(self):
		res = self.slip(is_saudi=True)
		emp = by_name(res, "Social Insurance (Employee Share)")[0]
		self.assertEqual(emp.amount, 853.13)  # (7000 + 1750) x 9.75%
		self.assertEqual(res.employer_gosi, 984.38)  # x 11.25%
		self.assertEqual(res.net, r2(9250 - 853.13))
		stat = by_name(res, "Social Insurance (Employer Share)")[0]
		self.assertTrue(stat.statistical)
		self.assertEqual(res.gross, 9250.0)  # the employer share is not added

	def test_gosi_cap(self):
		res = self.slip(is_saudi=True, lines=contract(basic=50000, housing=0, transport=0))
		self.assertEqual(by_name(res, "Social Insurance (Employee Share)")[0].amount, 4387.5)

	def test_gosi_per_employee_rate_override(self):
		res = self.slip(is_saudi=True, gosi_employee_rate=0.75, gosi_employer_rate=2.0)
		self.assertEqual(by_name(res, "Social Insurance (Employee Share)")[0].amount, 65.63)
		self.assertEqual(res.employer_gosi, 175.0)

	def test_gosi_for_everyone_when_configured(self):
		rules = PayrollRules(gosi_apply_to_saudi_only=False)
		res = compute_slip(SlipInput(SEP[0], SEP[1], contract(), is_saudi=False), rules)
		self.assertTrue(by_name(res, "Social Insurance (Employee Share)"))

	def test_joiner_is_prorated(self):
		res = self.slip(joining=date(2026, 9, 16), is_saudi=True)
		self.assertEqual(res.employed_days, 15)
		self.assertEqual(res.contribution_days, 15.0)
		self.assertEqual(by_name(res, "Basic Salary")[0].amount, 3500.0)
		self.assertEqual(by_name(res, "Transportation Allowance")[0].amount, 250.0)
		self.assertEqual(by_name(res, "Social Insurance (Employee Share)")[0].amount, 426.56)

	def test_leaver_is_prorated(self):
		res = self.slip(last_day=date(2026, 9, 10))
		self.assertEqual(res.employed_days, 10)
		self.assertAlmostEqual(res.gross, 9250 * 10 / 30, places=2)

	def test_31_day_month_uses_the_30_day_convention(self):
		start, end = month_bounds(2026, 10)
		res = compute_slip(SlipInput(start, end, contract()), RULES)
		self.assertEqual(res.gross, 9250.0)
		half = compute_slip(SlipInput(start, end, contract(), joining=date(2026, 10, 17)), RULES)
		self.assertEqual(half.employed_days, 15)
		self.assertEqual(half.contribution_days, 15.0)  # days employed / 30, as in Afal's structure
		self.assertEqual(half.gross, 4625.0)
		late_joiner = compute_slip(SlipInput(start, end, contract(), joining=date(2026, 10, 2)), RULES)
		self.assertEqual(late_joiner.contribution_days, 30.0)  # capped at a full month

	def test_quarterly_housing_is_paid_when_due_and_insured_monthly(self):
		def lines(due):
			return [
				Line("Basic Salary", EARNING, 7000.0, True, True, is_basic=True),
				Line("Housing Allowance", EARNING, 5250.0, True, True, period_months=3, due=due),
			]
		due = compute_slip(SlipInput(SEP[0], SEP[1], lines(True), is_saudi=True), RULES)
		off = compute_slip(SlipInput(SEP[0], SEP[1], lines(False), is_saudi=True), RULES)
		self.assertEqual(by_name(due, "Housing Allowance")[0].amount, 5250.0)
		self.assertEqual(due.gross, 12250.0)
		self.assertFalse(by_name(off, "Housing Allowance"))
		self.assertEqual(off.gross, 7000.0)
		# insurable base = 7000 + 5250 / 3 = 8750 in both months
		for res in (due, off):
			self.assertEqual(by_name(res, "Social Insurance (Employee Share)")[0].amount, 853.13)
		# the daily rate also uses the monthly equivalent
		self.assertEqual(off.daily_rate, r2(8750 / 30))

	def test_company_bears_both_insurance_shares(self):
		res = self.slip(is_saudi=True, gosi_borne_by_company=True)
		self.assertFalse(by_name(res, "Social Insurance (Employee Share)"))
		self.assertEqual(res.net, 9250.0)
		self.assertEqual(res.employer_gosi, r2(8750 * (11.25 + 9.75) / 100))

	def test_absence_and_unpaid_leave(self):
		res = self.slip(lines=contract(other=250), absent_days=2, unpaid_leave_days=1.25)
		daily = 9500 / 30
		self.assertEqual(by_name(res, "Absence Deduction")[0].amount, r2(2 * daily))
		self.assertEqual(by_name(res, "Unpaid Leave Deduction")[0].amount, r2(1.25 * daily))
		self.assertEqual(res.daily_rate, r2(daily))

	def test_overtime_uses_basic_over_30_over_8_times_1_5(self):
		res = self.slip(lines=contract(basic=4500, housing=0, transport=0), overtime_minutes=120)
		self.assertEqual(by_name(res, "Overtime")[0].amount, 56.25)

	def test_penalty_day_is_basic_over_30(self):
		res = self.slip(lines=contract(basic=4500, housing=0, transport=0), penalty_days=1, penalty_amount=20)
		self.assertEqual([last.amount for last in by_name(res, "Penalty Deduction")], [150.0, 20.0])

	def test_late_deduction_only_when_enabled(self):
		off = self.slip(late_minutes=60)
		self.assertFalse(by_name(off, "Late Deduction"))
		rules = PayrollRules(late_policy=LATE_PER_MINUTE)
		on = compute_slip(SlipInput(SEP[0], SEP[1], contract(), late_minutes=60, early_leave_minutes=30), rules)
		self.assertEqual(by_name(on, "Late Deduction")[0].amount, r2(9250 / 30 / 480 * 90))

	def test_advance_installment_and_extras(self):
		res = self.slip(advances=[("ADV-1", 500)], extra_earnings=[("Bonus", 1000)],
						extra_deductions=[("Traffic Fine", 100)])
		self.assertEqual(res.gross, 10250.0)
		self.assertEqual(res.total_deductions, 600.0)
		self.assertEqual(res.net, 9650.0)

	def test_categories_and_references(self):
		res = self.slip(is_saudi=True, absent_days=1, penalty_days=1, advances=[("ADV-9", 300)],
						extra_deductions=[("Fine", 50, "AAS-1")])
		cats = {last.component: last.category for last in res.lines}
		self.assertEqual(cats["Absence Deduction"], "attendance")
		self.assertEqual(cats["Penalty Deduction"], "penalty")
		self.assertEqual(cats["Social Insurance (Employee Share)"], "gosi")
		self.assertEqual(by_name(res, "Advance Recovery")[0].reference, "ADV-9")
		self.assertEqual(by_name(res, "Fine")[0].reference, "AAS-1")

	def test_negative_net_is_flagged(self):
		res = self.slip(advances=[("ADV-1", 20000)])
		self.assertTrue(res.warnings)

	def test_not_employed_raises(self):
		with self.assertRaises(ValueError):
			self.slip(joining=date(2026, 10, 5))

	def test_afal_sample_three_saudis_total_2730(self):
		"""Afal's first payroll run: employee insurance 2,730 for 3 Saudis (insurable base 28,000)."""
		total = 0.0
		for basic, housing in [(7000, 0), (12000, 0), (6000, 3000)]:
			res = self.slip(lines=contract(basic=basic, housing=housing, transport=0), is_saudi=True)
			total += by_name(res, "Social Insurance (Employee Share)")[0].amount
		self.assertEqual(r2(total), 2730.0)


class Leave(unittest.TestCase):
	def test_entitlement_21_then_30(self):
		self.assertEqual(leave.annual_entitlement(4.99), 21)
		self.assertEqual(leave.annual_entitlement(5.0), 30)

	def test_day_counting_skips_weekends_and_holidays(self):
		# Sun 2026-10-11 .. Sat 2026-10-17 with Fri(4) + Sat(5) off, Wed 14th a public holiday
		days = leave.count_leave_days(date(2026, 10, 11), date(2026, 10, 17), {4, 5}, {date(2026, 10, 14)})
		self.assertEqual(days, 4.0)
		every = leave.count_leave_days(date(2026, 10, 11), date(2026, 10, 17), {4, 5}, {date(2026, 10, 14)},
									   include_holidays=True)
		self.assertEqual(every, 7.0)
		with self.assertRaises(ValueError):
			leave.count_leave_days(date(2026, 10, 2), date(2026, 10, 1))

	SICK = [leave.Tier(1, 30, 100), leave.Tier(31, 90, 75), leave.Tier(91, 0, 0)]

	def test_sick_tiers_split(self):
		self.assertEqual(leave.pay_split(0, 10, self.SICK), [(100, 10)])
		self.assertEqual(leave.pay_split(25, 10, self.SICK), [(100, 5), (75, 5)])
		self.assertEqual(leave.unpaid_equivalent(leave.pay_split(25, 10, self.SICK)), 1.25)
		self.assertEqual(leave.pay_split(85, 10, self.SICK), [(75, 5), (0, 5)])
		self.assertEqual(leave.unpaid_equivalent(leave.pay_split(85, 10, self.SICK)), 6.25)
		self.assertEqual(leave.pay_split(95, 3, self.SICK), [(0, 3)])

	def test_without_tiers_uses_default_percent(self):
		self.assertEqual(leave.pay_split(0, 5, [], 100), [(100, 5)])
		self.assertEqual(leave.unpaid_equivalent(leave.pay_split(0, 5, [], 0)), 5)
		self.assertEqual(leave.pay_split(0, 0, self.SICK), [])

	def test_tiers_without_open_end_become_unpaid(self):
		self.assertEqual(leave.pay_split(28, 5, [leave.Tier(1, 30, 100)]), [(100, 2), (0, 3)])

	def test_exit_reentry_visa_fee(self):
		self.assertEqual(leave.exit_reentry_visa_fee(45, "Single"), (2, 200.0))
		self.assertEqual(leave.exit_reentry_visa_fee(100, "Single"), (4, 400.0))
		self.assertEqual(leave.exit_reentry_visa_fee(30, "Multiple"), (3, 500.0))
		self.assertEqual(leave.exit_reentry_visa_fee(150, "Multiple", persons=3), (5, 900.0 * 3))
		with self.assertRaises(ValueError):
			leave.exit_reentry_visa_fee(10, "Other")


def years(n):
	joining = date(2015, 1, 1)
	return joining, joining + timedelta(days=int(365 * n) - 1)


class EndOfService(unittest.TestCase):
	def test_full_award_formula(self):
		self.assertEqual(eos.full_award(10000, 4), 20000)
		self.assertEqual(eos.full_award(10000, 6), 35000)
		self.assertEqual(eos.full_award(10000, 11.7), 5 * 5000 + 6.7 * 10000)

	def test_afal_checks(self):
		"""The four cases Afal verified when the module was built."""
		j, last = years(11.7)
		self.assertAlmostEqual(eos.compute_eos(j, last, eos.RESIGNATION, 10000).fraction, 1.0)
		j, last = years(6)
		r = eos.compute_eos(j, last, eos.RESIGNATION, 10000)
		self.assertAlmostEqual(r.fraction, 2 / 3)
		self.assertEqual(r.eos_amount, 23333.33)
		j, last = years(2.5)
		r = eos.compute_eos(j, last, eos.RESIGNATION, 10000)
		self.assertAlmostEqual(r.fraction, 1 / 3)
		self.assertAlmostEqual(r.eos_amount, r.full_award / 3, places=2)
		self.assertAlmostEqual(r.service_years, 2.5, places=2)
		j, last = years(4)
		self.assertEqual(eos.compute_eos(j, last, eos.TERMINATION, 10000).eos_amount, 20000.0)

	def test_resignation_thresholds(self):
		self.assertEqual(eos.applicable_fraction(eos.RESIGNATION, 1.99), 0)
		self.assertAlmostEqual(eos.applicable_fraction(eos.RESIGNATION, 2.0), 1 / 3)
		self.assertAlmostEqual(eos.applicable_fraction(eos.RESIGNATION, 5.0), 2 / 3)
		self.assertEqual(eos.applicable_fraction(eos.RESIGNATION, 10.0), 1.0)

	def test_dismissal_and_special_cases(self):
		self.assertEqual(eos.applicable_fraction(eos.DISMISSAL, 20), 0)
		self.assertEqual(eos.applicable_fraction(eos.RETIREMENT, 1), 1.0)
		with self.assertRaises(ValueError):
			eos.applicable_fraction("quit", 3)

	def test_net_settlement(self):
		j, last = years(4)
		r = eos.compute_eos(j, last, eos.TERMINATION, 9000, unused_leave_days=10, other_dues=500,
							outstanding_advances=2000, other_deductions=300)
		self.assertEqual(r.leave_encashment, 3000.0)  # 10 x 9000 / 30
		self.assertEqual(r.net_settlement, r2(18000 + 3000 + 500 - 2000 - 300))

	def test_owing_employee_is_noted(self):
		j, last = years(1)
		r = eos.compute_eos(j, last, eos.DISMISSAL, 5000, outstanding_advances=1000)
		self.assertLess(r.net_settlement, 0)
		self.assertTrue(any("owes" in n for n in r.notes))

	def test_date_validation(self):
		with self.assertRaises(ValueError):
			eos.service_days(date(2026, 1, 2), date(2026, 1, 1))
		self.assertEqual(eos.service_days(date(2026, 1, 1), date(2026, 1, 1)), 1)


if __name__ == "__main__":
	unittest.main()
