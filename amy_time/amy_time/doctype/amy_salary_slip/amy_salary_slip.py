import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from amy_time.services import hr_payroll
from amy_time.services.money import r2
from amy_time.utils import fill_employee_info, notify_employee

LOCKED = ("Approved", "Paid")


class AmySalarySlip(Document):
	def validate(self):
		fill_employee_info(self)
		if self.end_date < self.start_date:
			frappe.throw(_("To Date cannot be before From Date."))
		self._totals()
		before = self.get_doc_before_save()
		if before:
			if before.status in LOCKED and self.status == "Draft":
				frappe.throw(_("An approved slip cannot go back to draft; cancel it and generate again."))
			if before.status in LOCKED and self.status == before.status and (
				flt(before.net_pay) != flt(self.net_pay) or len(before.lines) != len(self.lines)
			):
				frappe.throw(_("An approved slip cannot be edited."))
			if before.status == "Paid" and self.status == "Cancelled":
				frappe.throw(_("A paid slip cannot be cancelled."))
		elif self.status != "Draft":
			frappe.throw(_("A new slip starts as a draft."))
		clash = frappe.db.exists(
			"Amy Salary Slip",
			{"employee": self.employee, "start_date": self.start_date, "end_date": self.end_date,
			 "status": ["!=", "Cancelled"], "name": ["!=", self.name or ""]},
		)
		if clash and self.status != "Cancelled":
			frappe.throw(_("A salary slip for this employee and period already exists: {0}").format(clash))

	def _totals(self):
		earn = sum(flt(ln.amount) for ln in self.lines if ln.type == "Earning" and not ln.statistical)
		ded = sum(flt(ln.amount) for ln in self.lines if ln.type == "Deduction" and not ln.statistical)
		self.gross_pay, self.total_deductions = r2(earn), r2(ded)
		self.net_pay = r2(earn - ded)
		self.employer_gosi = r2(sum(flt(ln.amount) for ln in self.lines
								   if ln.statistical and ln.category == "gosi"))

	def on_update(self):
		before = self.get_doc_before_save()
		was = before.status if before else "Draft"
		if was == self.status:
			return
		if self.status == "Approved" and was == "Draft":
			if flt(self.net_pay) < 0:
				frappe.throw(_("The net pay is negative; fix the deductions before approving."))
			hr_payroll.slip_approved(self)
			notify_employee(self.employee, _("Salary slip ready"),
							_("Your salary slip for {0} is ready. Net pay: {1}.").format(
								self.end_date.strftime("%Y-%m") if hasattr(self.end_date, "strftime") else self.end_date,
								self.net_pay))
		elif self.status == "Cancelled" and was in ("Approved", "Draft"):
			if was == "Approved":
				hr_payroll.slip_reverted(self)

	def on_trash(self):
		if self.status in LOCKED:
			frappe.throw(_("An approved slip cannot be deleted; cancel it first."))
