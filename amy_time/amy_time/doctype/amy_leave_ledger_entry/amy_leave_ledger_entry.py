import frappe
from frappe import _
from frappe.model.document import Document


class AmyLeaveLedgerEntry(Document):
	"""Rows are written by allocations and leave requests. HR may add manual adjustments only."""

	def validate(self):
		if self.is_new() and self.entry_type != "Adjustment" and not self.reference_name:
			frappe.throw(_("Add a leave allocation or an adjustment instead of editing the ledger by hand."))
