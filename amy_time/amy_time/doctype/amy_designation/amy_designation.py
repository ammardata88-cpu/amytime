import frappe
from frappe import _
from frappe.model.document import Document


class AmyDesignation(Document):
	def on_trash(self):
		if frappe.db.exists("Amy Employee", {"designation": self.name}):
			frappe.throw(_("Employees still hold this designation."))
