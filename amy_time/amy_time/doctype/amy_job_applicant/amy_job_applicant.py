import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class AmyJobApplicant(Document):
	def validate(self):
		if self.rating and not 1 <= cint(self.rating) <= 5:
			frappe.throw(_("The rating must be between 1 and 5."))
		opening = frappe.db.get_value("Amy Job Opening", self.job_opening, "status")
		if opening == "Closed" and self.is_new():
			frappe.throw(_("This job opening is closed."))

	@frappe.whitelist()
	def create_employee(self):
		"""Turn a hired applicant into an employee file (HR completes the rest)."""
		self.check_permission("write")
		if self.employee:
			frappe.throw(_("An employee file was already created: {0}").format(self.employee))
		dept, desig = frappe.db.get_value("Amy Job Opening", self.job_opening, ["department", "designation"])
		emp = frappe.get_doc(
			{"doctype": "Amy Employee", "full_name": self.applicant_name, "email": self.email, "mobile": self.phone,
			 "department": dept, "designation": desig}
		)
		emp.insert()
		self.employee = emp.name
		self.status = "Hired"
		self.save()
		return emp.name
