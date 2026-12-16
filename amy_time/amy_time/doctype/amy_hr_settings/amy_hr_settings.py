import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class AmyHRSettings(Document):
	def validate(self):
		if not 26 <= cint(self.days_in_month) <= 31:
			frappe.throw(_("Salary Days per Month must be between 26 and 31."))
		if not 1 <= flt(self.hours_per_day) <= 24:
			frappe.throw(_("Working Hours per Day must be between 1 and 24."))
		if flt(self.overtime_multiplier) < 1:
			frappe.throw(_("The overtime multiplier cannot be below 1."))
		for field in ("gosi_employee_rate", "gosi_employer_rate"):
			if not 0 <= flt(self.get(field)) <= 100:
				frappe.throw(_("Insurance rates must be between 0 and 100."))
		if flt(self.gosi_cap) <= 0:
			frappe.throw(_("Maximum Insurable Wage must be greater than zero."))
		if flt(self.annual_days_short) < 0 or flt(self.annual_days_long) < 0:
			frappe.throw(_("Annual leave days cannot be negative."))
		if self.annual_leave_type and not frappe.db.get_value("Amy Leave Type", self.annual_leave_type, "is_balance_based"):
			frappe.throw(_("The annual leave type must use a leave balance."))
		if cint(self.post_journal_entry):
			missing = [f for f in ("company", "salary_expense_account", "payroll_payable_account")
					   if not self.get(f)]
			if missing:
				frappe.throw(_("Set the company, salary expense account and payroll payable account."))
