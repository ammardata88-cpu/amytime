import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from amy_time.services import hr_payroll


class AmyPayrollRun(Document):
	def validate(self):
		hr_payroll.set_run_period(self)

	def on_trash(self):
		if self.status in ("Approved", "Paid"):
			frappe.throw(_("An approved payroll run cannot be deleted; cancel it first."))
		for name in frappe.get_all("Amy Salary Slip", filters={"payroll_run": self.name}, pluck="name"):
			frappe.delete_doc("Amy Salary Slip", name, ignore_permissions=True, force=True)

	def _slips(self, status):
		return frappe.get_all("Amy Salary Slip", filters={"payroll_run": self.name, "status": status}, pluck="name")

	@frappe.whitelist()
	def generate_slips(self):
		self.check_permission("write")
		return hr_payroll.generate_run(self.name)

	@frappe.whitelist()
	def approve(self):
		self.check_permission("write")
		if self.status != "Slips Generated":
			frappe.throw(_("Generate the slips first."))
		drafts = self._slips("Draft")
		if not drafts:
			frappe.throw(_("There are no draft slips to approve."))
		bad = [n for n in drafts if frappe.db.get_value("Amy Salary Slip", n, "net_pay") < 0]
		if bad:
			frappe.throw(_("These slips have a negative net pay: {0}").format(", ".join(bad)))
		for name in drafts:
			slip = frappe.get_doc("Amy Salary Slip", name)
			slip.status = "Approved"
			slip.save(ignore_permissions=True)
		self.reload()
		hr_payroll.recompute_run(self)
		self.accrual_entry = hr_payroll.post_accrual(self)
		self.status = "Approved"
		self.save(ignore_permissions=True)
		return {"approved": len(drafts), "journal_entry": self.accrual_entry}

	@frappe.whitelist()
	def mark_paid(self, payment_date=None):
		self.check_permission("write")
		if self.status != "Approved":
			frappe.throw(_("Only an approved run can be marked as paid."))
		self.payment_date = getdate(payment_date) if payment_date else getdate()
		for name in self._slips("Approved"):
			slip = frappe.get_doc("Amy Salary Slip", name)
			slip.status = "Paid"
			slip.save(ignore_permissions=True)
		self.payment_entry = hr_payroll.post_payment(self)
		self.status = "Paid"
		self.save(ignore_permissions=True)
		return {"journal_entry": self.payment_entry}

	@frappe.whitelist()
	def cancel_run(self):
		self.check_permission("write")
		if self.status == "Paid":
			frappe.throw(_("A paid run cannot be cancelled."))
		for status in ("Approved", "Draft"):
			for name in self._slips(status):
				slip = frappe.get_doc("Amy Salary Slip", name)
				slip.status = "Cancelled"
				slip.save(ignore_permissions=True)
		self.status = "Cancelled"
		self.save(ignore_permissions=True)
		if self.accrual_entry:
			frappe.msgprint(_("Cancel the journal entry {0} in the accounts as well.").format(self.accrual_entry),
							indicator="orange")
