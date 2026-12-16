import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from amy_time.utils import fill_employee_info


class AmyAdditionalSalary(Document):
	def validate(self):
		fill_employee_info(self)
		if flt(self.amount) <= 0:
			frappe.throw(_("The amount must be greater than zero."))
		if not frappe.db.get_value("Amy Salary Component", self.component, "is_active"):
			frappe.throw(_("Salary component {0} is not active.").format(self.component))
		before = self.get_doc_before_save()
		if before and self.applied_in_slip and (
			before.status != self.status or flt(before.amount) != flt(self.amount)
			or before.component != self.component
		):
			frappe.throw(_("This item was already applied in slip {0}.").format(self.applied_in_slip))

	def on_trash(self):
		if self.applied_in_slip:
			frappe.throw(_("This item was already applied in slip {0}.").format(self.applied_in_slip))
