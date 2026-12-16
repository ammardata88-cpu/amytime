"""End-to-end checks that need a real Frappe site:  bench --site <site> run-tests --app amy_time

Covers: seed data, leave ledger, contract -> payroll run -> payment, end of service and the reports.
"""
import frappe
from frappe.utils import flt

try:  # v16
	from frappe.tests import IntegrationTestCase as _Base
except ImportError:  # v15
	from frappe.tests.utils import FrappeTestCase as _Base

from amy_time.services import hr_leave


def _employee(name, nationality, allow_app=0):
	doc = frappe.get_doc({
		"doctype": "Amy Employee", "full_name": name, "nationality": nationality,
		"date_of_joining": "2023-01-01", "allow_app": allow_app,
	})
	doc.insert()
	return doc.name


def _contract(employee, basic):
	doc = frappe.get_doc({
		"doctype": "Amy Employment Contract", "employee": employee, "start_date": "2026-01-01",
		"contract_type": "Open Ended", "salary_structure": frappe.db.get_value("Amy Salary Structure", {}, "name"),
	})
	doc.fill_from_structure(basic=basic)
	doc.status = "Active"
	doc.insert()
	return doc


class TestAmyHR(_Base):
	def test_seed_data(self):
		self.assertGreaterEqual(frappe.db.count("Amy Leave Type"), 8)
		self.assertTrue(frappe.db.exists("Amy Salary Component", "Basic Salary"))

	def test_leave_ledger(self):
		emp = _employee("Ledger Test", "Saudi")
		_contract(emp, 7000)
		self.assertEqual(hr_leave.balance(emp, "Annual Leave"), 21.0)
		req = frappe.get_doc({"doctype": "Amy Leave Request", "employee": emp, "leave_type": "Annual Leave",
							  "from_date": "2026-11-08", "to_date": "2026-11-12"})
		req.insert()
		req.status = "Approved"
		req.save()
		self.assertEqual(hr_leave.balance(emp, "Annual Leave"), 16.0)
		req.status = "Cancelled"
		req.save()
		self.assertEqual(hr_leave.balance(emp, "Annual Leave"), 21.0)
		too_long = frappe.get_doc({"doctype": "Amy Leave Request", "employee": emp, "leave_type": "Annual Leave",
								   "from_date": "2026-12-01", "to_date": "2027-02-28"})
		self.assertRaises(frappe.ValidationError, too_long.insert)

	def test_payroll_and_end_of_service(self):
		saudi = _employee("Payroll Saudi", "Saudi")
		expat = _employee("Payroll Expat", "Indian")
		_contract(saudi, 7000)
		_contract(expat, 4000)
		run = frappe.get_doc({"doctype": "Amy Payroll Run", "year": 2031, "month": "3"})
		run.insert()
		run.generate_slips()
		run.reload()
		slips = {s.employee: s for s in frappe.get_all(
			"Amy Salary Slip", filters={"payroll_run": run.name}, fields=["employee", "gross_pay", "net_pay"])}
		self.assertEqual(slips[saudi].gross_pay, 9450.0)
		self.assertEqual(flt(slips[saudi].net_pay), 8596.87)  # 9.75% of (7000 + 1750) deducted
		self.assertEqual(slips[expat].net_pay, 5400.0)  # not Saudi: no insurance
		run.approve()
		run.reload()
		run.mark_paid()
		run.reload()
		self.assertEqual(run.status, "Paid")
		eos = frappe.get_doc({"doctype": "Amy End of Service", "employee": saudi, "reason": "Resignation",
							  "last_working_date": "2026-12-31"})
		eos.insert()
		self.assertEqual(eos.applicable_fraction, 0.3333)
		self.assertAlmostEqual(eos.eos_amount, eos.full_award / 3, places=1)

	def test_reports_run(self):
		from frappe.desk.query_report import run

		for name in frappe.get_all("Report", filters={"module": "Amy Time"}, pluck="name"):
			result = run(name, filters={"from_date": "2026-11-01", "to_date": "2026-11-30", "year": 2026, "month": "11"})
			self.assertIn("columns", result)
