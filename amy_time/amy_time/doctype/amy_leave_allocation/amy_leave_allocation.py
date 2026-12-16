import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

from amy_time.services import hr_leave
from amy_time.utils import fill_employee_info


class AmyLeaveAllocation(Document):
	def validate(self):
		fill_employee_info(self)
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(_("To Date cannot be before From Date."))
		if flt(self.days) <= 0:
			frappe.throw(_("Days must be greater than zero."))
		if not frappe.db.get_value("Amy Leave Type", self.leave_type, "is_balance_based"):
			frappe.throw(_("{0} does not use a balance; allocations are only for balance-based leave types.").format(self.leave_type))

	def on_update(self):
		ref = ("Amy Leave Allocation", self.name)
		hr_leave.remove_entries(*ref)
		if self.status == "Active":
			hr_leave.post_entry(self.employee, self.leave_type, self.days, "Allocation", self.from_date, ref,
								self.remarks)

	def on_trash(self):
		hr_leave.remove_entries("Amy Leave Allocation", self.name)
