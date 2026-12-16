import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate

from amy_time.services import hr_leave, security

SAUDI_NAMES = {"saudi", "saudi arabia", "ksa", "سعودي", "سعودية", "المملكة العربية السعودية"}


class AmyEmployee(Document):
	def validate(self):
		self.full_name = (self.full_name or "").strip()
		self.username = (self.username or self.employee_no or self.id_number or self.name or "").strip().lower()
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

		self._validate_hr()

	def _validate_hr(self):
		if self.nationality and not cint(self.is_saudi) and self.nationality.strip().lower() in SAUDI_NAMES:
			self.is_saudi = 1
		if self.reports_to:
			if self.reports_to == self.name:
				frappe.throw(_("An employee cannot report to themselves."))
			seen, boss = {self.name}, self.reports_to
			while boss:  # no reporting loops
				if boss in seen:
					frappe.throw(_("The reporting line loops back to this employee."))
				seen.add(boss)
				boss = frappe.db.get_value("Amy Employee", boss, "reports_to")
		for field in ("gosi_employee_rate", "gosi_employer_rate"):
			if self.get(field) not in (None, "") and not 0 <= flt(self.get(field)) <= 100:
				frappe.throw(_("Insurance rates must be between 0 and 100."))
		if self.date_of_joining and self.birth_date and getdate(self.birth_date) >= getdate(self.date_of_joining):
			frappe.throw(_("The date of birth must be before the joining date."))
		if self.employment_status == "Terminated" and self.status == "Active":
			self.status = "Inactive"

	def on_update(self):
		# an employee who is no longer Active must lose every live session
		if self.status != "Active":
			self._revoke_sessions()
		hr_leave.post_opening_balance(self)
		if self.date_of_joining and self.employment_status != "Terminated":
			hr_leave.ensure_annual_allocation(self.name)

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

	@frappe.whitelist()
	def leave_summary(self):
		"""Leave balances for the form dashboard: [{leave_type, balance}]."""
		self.check_permission("read")
		types = frappe.get_all("Amy Leave Type", filters={"is_balance_based": 1, "is_active": 1}, pluck="name")
		return [{"leave_type": t, "balance": hr_leave.balance(self.name, t)} for t in types]
