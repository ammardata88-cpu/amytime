import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, getdate

from amy_time.services import daily
from amy_time.utils import fill_employee_info, to_time


class AmyTimeChange(Document):
	def validate(self):
		fill_employee_info(self)
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(_("To Date cannot be before From Date."))
		if date_diff(self.to_date, self.from_date) > 366:
			frappe.throw(_("A time change cannot span more than one year."))
		if not self.is_off:
			start, end = to_time(self.start_time), to_time(self.end_time)
			if start is None or end is None:
				frappe.throw(_("Set the new shift start and end, or mark the period as a day off."))
			if start == end:
				frappe.throw(_("Shift start and end cannot be the same."))
		else:
			self.start_time = self.end_time = None

	def on_update(self):
		ranges = [(self.from_date, self.to_date)]
		before = self.get_doc_before_save()
		if before is not None and (str(before.from_date), str(before.to_date)) != (str(self.from_date), str(self.to_date)):
			ranges.append((before.from_date, before.to_date))  # the old period changes too
		for start, end in ranges:
			daily.rebuild_range_async(self.employee, start, end)

	def after_delete(self):
		daily.rebuild_range_async(self.employee, self.from_date, self.to_date)
