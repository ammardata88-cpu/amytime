import re

import frappe
from frappe import _
from frappe.model.document import Document

from amy_time.services import security


class AmyEmployee(Document):
	def validate(self):
		self.username = (self.username or "").strip().lower()
		if not self.username or re.search(r"\s", self.username):
			frappe.throw(_("Username is required and cannot contain spaces."))
		if len(self.username) > 140:
			frappe.throw(_("Username is too long."))

		if self.status == "Pending Activation" and not self.activation_code:
			self.activation_code = security.new_activation_code()
		if self.status == "Active" and not self.password_hash and not self.is_new():
			frappe.msgprint(
				_("This employee is Active but has no password yet, so they cannot log in. Use 'Reset Password' to issue an activation code."),
				indicator="orange",
				alert=True,
			)

	def on_update(self):
		# an employee who is no longer Active must lose every live session
		if self.status != "Active":
			self._revoke_sessions()

	def _revoke_sessions(self):
		for device in frappe.get_all("Amy Device", filters={"employee": self.name}, pluck="name"):
			frappe.db.set_value("Amy Device", device, {"token": None, "token_expires": None}, update_modified=False)

	# -- desk buttons ------------------------------------------------------
	@frappe.whitelist()
	def regenerate_activation_code(self):
		self.check_permission("write")
		if self.status != "Pending Activation":
			frappe.throw(_("Only employees waiting for activation have an activation code."))
		self.activation_code = security.new_activation_code()
		self.failed_attempts, self.locked_until = 0, None
		self.save()
		return self.activation_code

	@frappe.whitelist()
	def reset_password(self):
		"""Back to 'Pending Activation' with a fresh code; the employee picks a new password."""
		self.check_permission("write")
		self.password_hash = ""
		self.status = "Pending Activation"
		self.activation_code = security.new_activation_code()
		self.failed_attempts, self.locked_until = 0, None
		self.save()
		return self.activation_code

	@frappe.whitelist()
	def reset_face(self):
		self.check_permission("write")
		self.face_descriptor = self.face_photo = None
		self.face_status = "Not Enrolled"
		self.save()

	@frappe.whitelist()
	def unlock(self):
		self.check_permission("write")
		self.failed_attempts, self.locked_until = 0, None
		self.save()
