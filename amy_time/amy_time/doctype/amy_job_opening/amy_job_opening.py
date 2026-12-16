import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate


class AmyJobOpening(Document):
	def validate(self):
		if cint(self.positions) < 1:
			frappe.throw(_("Positions must be at least 1."))
		if self.closing_date and self.opened_on and getdate(self.closing_date) < getdate(self.opened_on):
			frappe.throw(_("The closing date is before the opening date."))
