import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

from amy_time.services import hr_payroll
from amy_time.utils import fill_employee_info


class AmyEmploymentContract(Document):
	def validate(self):
		fill_employee_info(self)
		if self.end_date and getdate(self.end_date) < getdate(self.start_date):
			frappe.throw(_("The end date is before the start date."))
		if self.contract_type == "Open Ended":
			self.end_date = None
		elif self.status == "Active" and not self.end_date:
			frappe.throw(_("A fixed-term contract needs an end date."))
		seen = set()
		for row in self.lines:
			if row.component in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.component))
			seen.add(row.component)
			if flt(row.amount) < 0:
				frappe.throw(_("Row {0}: the amount cannot be negative.").format(row.idx))
		hr_payroll.contract_totals(self)
		before = self.get_doc_before_save()
		if before and before.status == "Active" and self.status == "Active" and (
			flt(before.basic_salary) != flt(self.basic_salary) or flt(before.total_salary) != flt(self.total_salary)
			or getdate(before.start_date) != getdate(self.start_date)
		):
			frappe.throw(_("An active contract cannot be re-priced. Create a new contract from the new start date."))

	def before_save(self):
		if self.status == "Active" and (self.is_new() or self.has_value_changed("status")):
			self.approved_by = frappe.session.user

	def on_update(self):
		if self.status == "Active":
			hr_payroll.activate_contract(self)
		else:
			hr_payroll.refresh_employee_pay(self.employee)

	def on_trash(self):
		if self.status == "Active":
			frappe.throw(_("End or cancel the contract before deleting it."))

	@frappe.whitelist()
	def fill_from_structure(self, basic=None):
		self.check_permission("write")
		current = next((r.amount for r in self.lines if frappe.db.get_value(
			"Amy Salary Component", r.component, "is_basic")), None)
		basic = flt(basic) or flt(current)
		if basic <= 0:
			frappe.throw(_("Enter the basic salary."))
		hr_payroll.fill_from_structure(self, basic)
		hr_payroll.contract_totals(self)
		return self.as_dict()
