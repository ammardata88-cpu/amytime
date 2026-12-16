import frappe
from frappe import _
from frappe.model.document import Document


class AmyHolidayList(Document):
	def validate(self):
		seen = set()
		for row in self.holidays:
			key = str(row.holiday_date)
			if key in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, key))
			seen.add(key)
		self.holidays.sort(key=lambda r: str(r.holiday_date))
		for i, row in enumerate(self.holidays, 1):
			row.idx = i
