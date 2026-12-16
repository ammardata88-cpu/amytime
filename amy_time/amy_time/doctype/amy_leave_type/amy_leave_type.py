import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class AmyLeaveType(Document):
	def validate(self):
		if not 0 <= flt(self.pay_percent) <= 100:
			frappe.throw(_("Paid % must be between 0 and 100."))
		last_to = 0
		for row in sorted(self.tiers, key=lambda r: cint(r.from_day)):
			if cint(row.from_day) < 1:
				frappe.throw(_("Row {0}: 'From Day' must be at least 1.").format(row.idx))
			if cint(row.to_day) and cint(row.to_day) < cint(row.from_day):
				frappe.throw(_("Row {0}: 'To Day' is before 'From Day'.").format(row.idx))
			if not 0 <= flt(row.pay_percent) <= 100:
				frappe.throw(_("Row {0}: Paid % must be between 0 and 100.").format(row.idx))
			if cint(row.from_day) <= last_to:
				frappe.throw(_("Row {0}: the pay tiers overlap.").format(row.idx))
			if not cint(row.to_day):
				last_to = 10**9
			else:
				last_to = cint(row.to_day)
		if flt(self.max_days_per_year) < 0:
			frappe.throw(_("Maximum Days per Year cannot be negative."))

	def on_trash(self):
		if frappe.db.exists("Amy Leave Request", {"leave_type": self.name}):
			frappe.throw(_("Leave requests use this type; deactivate it instead."))
