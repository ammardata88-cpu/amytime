from frappe import _
from frappe.model.document import Document

from amy_time.services import requests as req
from amy_time.utils import fill_employee_info


class AmyAttendanceRequest(Document):
	"""An employee forgot to check in and asks HR to add the check-in at a given time."""

	def validate(self):
		fill_employee_info(self)
		req.validate_not_future(self.date, _("Date"))

	def before_save(self):
		req.stamp_review(self)

	def on_update(self):
		req.notify_review(self, _("check-in"))
		req.create_manual_punch(self, "IN")  # the punch itself rebuilds the daily record
		req.rebuild_day(self, self.date)
