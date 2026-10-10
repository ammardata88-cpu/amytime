import frappe
from frappe.model.document import Document

from amy_time.services import registration
from amy_time.utils import fill_employee_info


class AmyRegistrationRequest(Document):
	def validate(self):
		fill_employee_info(self)
		emp = frappe.db.get_value("Amy Employee", self.employee, ["username", "employee_no"], as_dict=True)
		if emp:
			self.username, self.employee_no = emp.username, emp.employee_no

	@frappe.whitelist()
	def approve(self, ignore_duplicate=0):
		self.check_permission("write")
		registration.approve(self, ignore_duplicate=bool(int(ignore_duplicate or 0)))
		return self.status

	@frappe.whitelist()
	def reject(self, reason=None):
		self.check_permission("write")
		registration.reject(self, reason)
		return self.status
