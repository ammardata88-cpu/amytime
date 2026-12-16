"""Default HR data: leave types (Saudi Labour Law), salary components and a salary structure.

Everything is created only when missing, so running it again (install, patch, migrate) is safe
and never overwrites what HR changed."""

from __future__ import annotations

import frappe

ANNUAL = "Annual Leave"

LEAVE_TYPES = [
	{"leave_type_name": ANNUAL, "is_balance_based": 1, "carry_forward": 1, "pay_percent": 100, "include_holidays": 0},
	{"leave_type_name": "Sick Leave", "pay_percent": 100, "include_holidays": 1, "requires_attachment": 1,
	 "tiers": [(1, 30, 100), (31, 90, 75), (91, 0, 0)]},
	{"leave_type_name": "Marriage Leave", "max_days_per_year": 5, "include_holidays": 1, "once_in_tenure": 1},
	{"leave_type_name": "Hajj Leave", "max_days_per_year": 10, "include_holidays": 1, "once_in_tenure": 1},
	{"leave_type_name": "Bereavement Leave - 1st Degree Relative", "max_days_per_year": 5, "include_holidays": 1},
	{"leave_type_name": "Bereavement Leave - 2nd Degree Relative", "max_days_per_year": 3, "include_holidays": 1},
	{"leave_type_name": "Maternity Leave", "max_days_per_year": 90, "include_holidays": 1, "gender": "Female"},
	{"leave_type_name": "Leave Without Pay", "pay_percent": 0, "include_holidays": 1},
]

# name, type, is_basic, depends_on_payment_days, insurable, counts_for_eos
COMPONENTS = [
	("Basic Salary", "Earning", 1, 1, 1, 1),
	("Housing Allowance", "Earning", 0, 1, 1, 1),
	("Transportation Allowance", "Earning", 0, 1, 0, 1),
	("Phone Allowance", "Earning", 0, 1, 0, 1),
	("Other Allowances", "Earning", 0, 1, 0, 1),
	("Bonus", "Earning", 0, 0, 0, 0),
	("Other Deduction", "Deduction", 0, 0, 0, 0),
]

STRUCTURE = "Standard (Basic + 25% Housing + 10% Transport)"
STRUCTURE_LINES = [("Basic Salary", "Fixed", 0), ("Housing Allowance", "Percent of Basic", 25),
				   ("Transportation Allowance", "Percent of Basic", 10)]


def seed_hr() -> None:
	for name, kind, basic, depends, insurable, eos in COMPONENTS:
		if not frappe.db.exists("Amy Salary Component", name):
			frappe.get_doc(
				{"doctype": "Amy Salary Component", "component_name": name, "type": kind, "is_basic": basic,
				 "depends_on_payment_days": depends, "insurable": insurable, "counts_for_eos": eos}
			).insert(ignore_permissions=True)

	for spec in LEAVE_TYPES:
		if frappe.db.exists("Amy Leave Type", spec["leave_type_name"]):
			continue
		doc = {k: v for k, v in spec.items() if k != "tiers"}
		doc["doctype"] = "Amy Leave Type"
		doc["tiers"] = [{"from_day": a, "to_day": b, "pay_percent": c} for a, b, c in spec.get("tiers", [])]
		frappe.get_doc(doc).insert(ignore_permissions=True)

	if not frappe.db.exists("Amy Salary Structure", STRUCTURE):
		frappe.get_doc(
			{"doctype": "Amy Salary Structure", "structure_name": STRUCTURE,
			 "lines": [{"component": c, "amount_type": t, "value": v} for c, t, v in STRUCTURE_LINES]}
		).insert(ignore_permissions=True)

	settings = frappe.get_doc("Amy HR Settings")
	if not settings.annual_leave_type:
		settings.annual_leave_type = ANNUAL
		settings.flags.ignore_permissions = True
		settings.save()
