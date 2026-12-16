import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class AmySalaryComponent(Document):
	def validate(self):
		if self.type == "Deduction":
			self.is_basic = self.insurable = self.counts_for_eos = self.depends_on_payment_days = 0
		if cint(self.is_basic):
			other = frappe.db.exists("Amy Salary Component", {"is_basic": 1, "name": ["!=", self.name or ""]})
			if other:
				frappe.throw(_("{0} is already the basic salary component.").format(other))
			self.depends_on_payment_days = 1
			self.counts_for_eos = 1
