import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from amy_time.services import requests as req
from amy_time.utils import fill_employee_info


class AmyOvertimeRequest(Document):
	def validate(self):
		fill_employee_info(self)
		if not 1 <= cint(self.minutes) <= 24 * 60:
			frappe.throw(_("Overtime Duration must be between 1 and 1440 minutes."))

	def before_save(self):
		req.stamp_review(self)

	def on_update(self):
		req.notify_review(self, _("overtime"))
		req.rebuild_day(self, self.date)
		before = self.get_doc_before_save()
		if before is not None and str(before.date) != str(self.date):
			req.rebuild_day(self, before.date)

	def after_delete(self):
		req.rebuild_day(self, self.date)
