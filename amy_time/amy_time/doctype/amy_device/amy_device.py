from frappe.model.document import Document

from amy_time.utils import fill_employee_info


class AmyDevice(Document):
	def validate(self):
		fill_employee_info(self)

	def before_save(self):
		# a device that is not Active must not keep a working session
		if self.status != "Active":
			self.token = None
			self.token_expires = None
