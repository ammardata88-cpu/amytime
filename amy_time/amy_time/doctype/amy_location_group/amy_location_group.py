import frappe
from frappe import _
from frappe.model.document import Document


class AmyLocationGroup(Document):
	def validate(self):
		seen = set()
		for row in self.locations:
			if row.location in seen:
				frappe.throw(_("Row {0}: location {1} is listed twice.").format(row.idx, row.location))
			seen.add(row.location)
		if not self.locations and not self.allow_anywhere:
			frappe.msgprint(
				_("This group has no locations: employees using it will not be able to punch (unless 'anywhere' is allowed)."),
				indicator="orange",
				alert=True,
			)

	def on_update(self):
		frappe.clear_document_cache(self.doctype, self.name)
