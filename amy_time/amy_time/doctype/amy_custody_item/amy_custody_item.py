import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from amy_time.utils import fill_employee_info


class AmyCustodyItem(Document):
	def validate(self):
		fill_employee_info(self)
		if self.returned_on and getdate(self.returned_on) < getdate(self.issued_on):
			frappe.throw(_("The return date is before the issue date."))
		if self.returned_on and self.status == "Issued":
			self.status = "Returned"
