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
		self._check_accounts()

	def _check_accounts(self):
		"""Accounts of type Receivable / Payable force a party on every journal row, which payroll does not have."""
		fields = ("salary_expense_account", "payroll_payable_account", "gosi_payable_account",
				  "advance_account", "other_deductions_account", "bank_account")
		for field in fields:
			account = self.get(field)
			if not account:
				continue
			row = frappe.db.get_value("Account", account, ["company", "is_group", "account_type"], as_dict=True)
			if not row:
				continue
			label = self.meta.get_label(field)
			if row.is_group:
				frappe.throw(_("{0}: {1} is a group account. Choose a ledger account.").format(label, account))
			if self.company and row.company != self.company:
				frappe.throw(_("{0}: {1} belongs to another company.").format(label, account))
			if row.account_type in ("Receivable", "Payable"):
				frappe.throw(_("{0}: {1} is a {2} account and needs a party on every entry. Choose an ordinary liability / asset account (for example a Salaries Payable account of no special type).").format(label, account, row.account_type))  # noqa: E501
