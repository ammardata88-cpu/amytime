import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class AmyTimeSettings(Document):
	def validate(self):
		if not 0.2 <= flt(self.face_threshold) <= 0.9:
			frappe.throw(_("Match Threshold must be between 0.2 and 0.9 (recommended 0.45 - 0.55)."))
		if cint(self.max_gps_accuracy_m) < 10:
			frappe.throw(_("Max Accepted GPS Error must be at least 10 metres."))
		if cint(self.min_minutes_between_punches) < 0:
			frappe.throw(_("Minimum Gap Between Punches cannot be negative."))
		if not 1 <= cint(self.token_ttl_days) <= 365:
			frappe.throw(_("Login Validity must be between 1 and 365 days."))
		if cint(self.max_failed_attempts) < 3:
			frappe.throw(_("Max Failed Logins must be at least 3."))
		if cint(self.lockout_minutes) < 1:
			frappe.throw(_("Lockout Duration must be at least 1 minute."))
		if not 0 <= cint(self.punch_window_hours) <= 12:
			frappe.throw(_("Overnight Punch Window must be between 0 and 12 hours."))
		if self.punch_method == "device" and cint(self.require_face):
			frappe.msgprint(
				_("Punch method is 'device only': the face check will not be applied to punches."),
				indicator="orange",
				alert=True,
			)
