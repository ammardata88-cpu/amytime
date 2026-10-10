import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime

from amy_time.utils import fill_employee_info, notify_employee


class AmyRejectedPunch(Document):
	def validate(self):
		fill_employee_info(self)

	@frappe.whitelist()
	def accept(self):
		"""HR decides the rejection was wrong: create the approved punch at the original time."""
		self.check_permission("write")
		if self.review_status != "Open":
			frappe.throw(_("This record was already reviewed."))
		if self.log_type not in ("IN", "OUT"):
			frappe.throw(_("Punch type is missing; create the punch manually instead."))
		punch = frappe.get_doc(
			{
				"doctype": "Amy Punch",
				"employee": self.employee,
				"log_type": self.log_type,
				"punch_time": get_datetime(self.punch_time),
				"status": "Approved",
				"source": "Manual",
				"note": _("Accepted from rejected punch {0} ({1})").format(self.name, _(self.reason)),
				"location": self.location,
				"distance_m": self.distance_m,
				"latitude": self.latitude,
				"longitude": self.longitude,
				"accuracy_m": self.accuracy_m,
				"device_id": self.device_id,
				"face_distance": self.face_distance,
			}
		)
		punch.insert()
		self.punch = punch.name
		self.review_status = "Accepted"
		self.save()
		notify_employee(self.employee, _("Punch accepted"), _("Your punch at {0} was accepted by HR.").format(self.punch_time))
		return punch.name

	@frappe.whitelist()
	def dismiss(self):
		self.check_permission("write")
		if self.review_status != "Open":
			frappe.throw(_("This record was already reviewed."))
		self.review_status = "Dismissed"
		self.save()
