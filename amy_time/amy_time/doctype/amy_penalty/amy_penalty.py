import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from amy_time.utils import fill_employee_info


class AmyPenalty(Document):
	def validate(self):
		fill_employee_info(self)
		if self.penalty_type == "Days Deduction":
			if not 0 < flt(self.days) <= 30:
				frappe.throw(_("Days to Deduct must be between 0 and 30."))
			self.amount = 0
		elif self.penalty_type == "Fixed Amount":
			if flt(self.amount) <= 0:
				frappe.throw(_("Enter the penalty amount."))
			self.days = 0
		else:
			self.days = self.amount = 0
		before = self.get_doc_before_save()
		if before and self.applied_in_slip and (
			before.status != self.status or flt(before.days) != flt(self.days) or flt(before.amount) != flt(self.amount)
		):
			frappe.throw(_("This penalty was already deducted in slip {0}.").format(self.applied_in_slip))

	def before_save(self):
		if self.status in ("Approved", "Rejected") and (self.is_new() or self.has_value_changed("status")):
			self.approved_by = frappe.session.user

	def on_trash(self):
		if self.applied_in_slip:
			frappe.throw(_("This penalty was already deducted in slip {0}.").format(self.applied_in_slip))
