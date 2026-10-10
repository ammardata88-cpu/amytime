from datetime import datetime

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from amy_time.services import requests as req
from amy_time.utils import fill_employee_info, to_time


class AmyLeavePermission(Document):
	def validate(self):
		fill_employee_info(self)
		start, end = to_time(self.from_time), to_time(self.to_time)
		if start is None or end is None or end <= start:
			frappe.throw(_("'To Time' must be after 'From Time' on the same day."))
		day = getdate(self.date)
		self.minutes = int((datetime.combine(day, end) - datetime.combine(day, start)).total_seconds() // 60)
		if self.minutes > 12 * 60:
			frappe.throw(_("A permission cannot be longer than 12 hours."))

	def before_save(self):
		req.stamp_review(self)

	def on_update(self):
		req.notify_review(self, _("permission"))
		req.rebuild_day(self, self.date)
		before = self.get_doc_before_save()
		if before is not None and str(before.date) != str(self.date):
			req.rebuild_day(self, before.date)

	def after_delete(self):
		req.rebuild_day(self, self.date)
