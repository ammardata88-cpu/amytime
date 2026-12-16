import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

from amy_time.utils import fill_employee_info


def rating_for(score: float) -> str:
	if score >= 4.5:
		return "Outstanding"
	if score >= 3.5:
		return "Exceeds Expectations"
	if score >= 2.5:
		return "Meets Expectations"
	return "Needs Improvement"


class AmyPerformanceAppraisal(Document):
	def validate(self):
		fill_employee_info(self)
		if getdate(self.period_to) < getdate(self.period_from):
			frappe.throw(_("The period end is before its start."))
		if self.reviewer and self.reviewer == self.employee:
			frappe.throw(_("An employee cannot review themselves."))
		total_weight = sum(flt(g.weight) for g in self.goals)
		if abs(total_weight - 100) > 0.01:
			frappe.throw(_("The goal weights must add up to 100% (now {0}%).").format(round(total_weight, 2)))
		for g in self.goals:
			if g.score not in (None, "") and not 0 <= flt(g.score) <= 5:
				frappe.throw(_("Row {0}: the score must be between 0 and 5.").format(g.idx))
		if self.status != "Draft" and any(g.score in (None, "") for g in self.goals):
			frappe.throw(_("Score every goal before submitting the appraisal."))
		self.total_score = round(sum(flt(g.weight) * flt(g.score) for g in self.goals) / 100.0, 2)
		self.rating = rating_for(self.total_score) if self.status != "Draft" else ""
