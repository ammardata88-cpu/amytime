import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_to_date, get_datetime, now_datetime

from amy_time.services import checkin, daily
from amy_time.utils import fill_employee_info


class AmyPunch(Document):
	def validate(self):
		fill_employee_info(self)
		if self.log_type not in ("IN", "OUT"):
			frappe.throw(_("Punch Type must be IN or OUT."))
		if get_datetime(self.punch_time) > add_to_date(now_datetime(), minutes=5):
			frappe.throw(_("Punch Time cannot be in the future."))
		self.attendance_date = daily.attendance_date_for(self.employee, self.punch_time)

	def on_update(self):
		if self.status == "Approved":
			checkin.sync_punch(self)
		days = {self.attendance_date}
		before = self.get_doc_before_save()
		if before is not None and before.attendance_date:
			days.add(before.attendance_date)  # the punch moved to another day: refresh both
		for day in days:
			if day:
				daily.build_daily_record(self.employee, day)

	def after_delete(self):
		# the row is gone now, so rebuild so the daily record no longer counts it
		if self.attendance_date:
			daily.build_daily_record(self.employee, self.attendance_date)
