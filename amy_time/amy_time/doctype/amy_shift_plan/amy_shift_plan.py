import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from amy_time.utils import to_time


class AmyShiftPlan(Document):
	def validate(self):
		if cint(self.grace_in_minutes) < 0 or cint(self.grace_out_minutes) < 0:
			frappe.throw(_("Grace periods cannot be negative."))
		seen = set()
		for row in self.days:
			if row.weekday in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, _(row.weekday)))
			seen.add(row.weekday)
			if cint(row.is_off):
				row.start_time = row.end_time = None
				continue
			start, end = to_time(row.start_time), to_time(row.end_time)
			if start is None or end is None:
				frappe.throw(_("Row {0}: set both shift start and end for {1}, or mark it as a day off.").format(row.idx, _(row.weekday)))
			if start == end:
				frappe.throw(_("Row {0}: shift start and end cannot be the same.").format(row.idx))

	def on_update(self):
		frappe.clear_document_cache(self.doctype, self.name)
