import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class AmyLocation(Document):
	def validate(self):
		if not -90 <= flt(self.latitude) <= 90 or not -180 <= flt(self.longitude) <= 180:
			frappe.throw(_("Latitude / Longitude are out of range."))
		if flt(self.latitude) == 0 and flt(self.longitude) == 0:
			frappe.throw(_("Please pick the location on the map or enter its coordinates."))
		if not 10 <= cint(self.radius_m) <= 5000:
			frappe.throw(_("Allowed Radius must be between 10 and 5000 metres."))
