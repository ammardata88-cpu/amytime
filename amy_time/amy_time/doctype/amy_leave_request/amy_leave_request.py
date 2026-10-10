import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, getdate

from amy_time.services import daily
from amy_time.services import requests as req
from amy_time.utils import fill_employee_info


class AmyLeaveRequest(Document):
	def validate(self):
		fill_employee_info(self)
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(_("To Date cannot be before From Date."))
		if date_diff(self.to_date, self.from_date) > 365:
			frappe.throw(_("A leave cannot be longer than one year."))
		if self.status in ("Pending", "Approved"):
			clash = frappe.db.exists(
				"Amy Leave Request",
				{
					"employee": self.employee,
					"status": ["in", ["Pending", "Approved"]],
					"from_date": ["<=", self.to_date],
					"to_date": [">=", self.from_date],
					"name": ["!=", self.name],
				},
			)
			if clash:
				frappe.throw(_("This period overlaps another leave request: {0}").format(clash))

	def before_save(self):
		req.stamp_review(self)

	def on_update(self):
		req.notify_review(self, _("leave"))
		ranges = [(self.from_date, self.to_date)]
		before = self.get_doc_before_save()
		if before is not None and (str(before.from_date), str(before.to_date)) != (str(self.from_date), str(self.to_date)):
			ranges.append((before.from_date, before.to_date))
		for start, end in ranges:
			daily.rebuild_range_async(self.employee, start, end)

	def after_delete(self):
		daily.rebuild_range_async(self.employee, self.from_date, self.to_date)
