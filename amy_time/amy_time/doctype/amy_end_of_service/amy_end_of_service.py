import frappe
from frappe import _
from frappe.model.document import Document

from amy_time.services import hr_eos
from amy_time.utils import fill_employee_info


class AmyEndofService(Document):
	def validate(self):
		fill_employee_info(self)
		other = frappe.db.exists(
			"Amy End of Service", {"employee": self.employee, "name": ["!=", self.name or ""]})
		if other:
			frappe.throw(_("{0} already has an end-of-service settlement: {1}").format(self.employee_name, other))
		before = self.get_doc_before_save()
		if before and before.status in ("Approved", "Paid") and self.status == "Draft":
			frappe.throw(_("An approved settlement cannot go back to draft."))
		if before and before.status != "Draft" and self.status == before.status:
			frappe.throw(_("An approved settlement cannot be edited."))
		hr_eos.prepare(self)

	def before_save(self):
		if self.status == "Approved" and (self.is_new() or self.has_value_changed("status")):
			self.approved_by = frappe.session.user

	def on_update(self):
		before = self.get_doc_before_save()
		was = before.status if before else "Draft"
		if self.status == "Approved" and was == "Draft":
			hr_eos.on_approved(self)
		elif self.status == "Paid" and was != "Paid":
			if was == "Draft":
				hr_eos.on_approved(self)
			hr_eos.on_paid(self)

	def on_trash(self):
		if self.status != "Draft":
			frappe.throw(_("Only a draft settlement can be deleted."))
