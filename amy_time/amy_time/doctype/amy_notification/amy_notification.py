import frappe
from frappe import _
from frappe.model.document import Document


class AmyNotification(Document):
	def validate(self):
		if self.target == "Department":
			if not self.department:
				frappe.throw(_("Choose the department this notification is for."))
			self.employee = None
		elif self.target == "Employee":
			if not self.employee:
				frappe.throw(_("Choose the employee this notification is for."))
			self.department = None
		else:
			self.department = self.employee = None
