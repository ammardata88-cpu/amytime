import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class AmySalaryStructure(Document):
	def validate(self):
		seen = set()
		for row in self.lines:
			if row.component in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.component))
			seen.add(row.component)
			kind, basic = frappe.db.get_value("Amy Salary Component", row.component, ["type", "is_basic"])
			if kind != "Earning":
				frappe.throw(_("Row {0}: only earnings can be part of a structure.").format(row.idx))
			if flt(row.value) < 0:
				frappe.throw(_("Row {0}: the value cannot be negative.").format(row.idx))
			if cint(basic) and row.amount_type != "Fixed":
				frappe.throw(_("Row {0}: the basic salary line must be a fixed amount.").format(row.idx))
		if not any(cint(frappe.db.get_value("Amy Salary Component", r.component, "is_basic")) for r in self.lines):
			frappe.throw(_("The structure needs a basic salary line."))
