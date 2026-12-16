import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt

from amy_time.services.money import r2
from amy_time.utils import fill_employee_info


class AmyEmployeeAdvance(Document):
	def validate(self):
		fill_employee_info(self)
		if flt(self.amount) <= 0:
			frappe.throw(_("The advance amount must be greater than zero."))
		if cint(self.installments) < 1:
			frappe.throw(_("The number of installments must be at least 1."))
		self.installment_amount = r2(flt(self.amount) / cint(self.installments))
		self.refresh_outstanding()

	def refresh_outstanding(self):
		"""Keep outstanding / status in step with what payroll recovered."""
		self.outstanding = r2(max(flt(self.amount) - flt(self.recovered), 0))
		if self.status in ("Approved", "Repaying", "Closed"):
			if self.outstanding <= 0.004:
				self.status = "Closed"
			elif flt(self.recovered) > 0:
				self.status = "Repaying"
			else:
				self.status = "Approved"

	def before_save(self):
		if self.status in ("Approved", "Rejected") and (self.is_new() or self.has_value_changed("status")):
			self.approved_by = frappe.session.user

	def on_trash(self):
		if flt(self.recovered):
			frappe.throw(_("Part of this advance was already recovered through payroll."))
