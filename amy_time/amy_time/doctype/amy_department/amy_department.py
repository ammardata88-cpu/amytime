import frappe
from frappe import _
from frappe.model.document import Document


class AmyDepartment(Document):
	def validate(self):
		self.department_name = (self.department_name or "").strip()

	def on_trash(self):
		if frappe.db.exists("Amy Employee", {"department": self.name}):
			frappe.throw(_("Employees still belong to this department."))
