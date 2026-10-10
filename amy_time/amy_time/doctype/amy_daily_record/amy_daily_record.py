import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from amy_time.services import daily
from amy_time.utils import WEEKDAYS, fill_employee_info


class AmyDailyRecord(Document):
	def validate(self):
		fill_employee_info(self)
		self.weekday = WEEKDAYS[getdate(self.date).weekday()]
		clash = frappe.db.exists(
			"Amy Daily Record", {"employee": self.employee, "date": self.date, "name": ["!=", self.name]}
		)
		if clash:
			frappe.throw(
				_("A daily record for {0} on {1} already exists: {2}").format(self.employee_name, self.date, clash),
				frappe.DuplicateEntryError,
			)

	@frappe.whitelist()
	def recalculate(self):
		self.check_permission("write")
		daily.build_daily_record(self.employee, self.date)
		self.reload()
