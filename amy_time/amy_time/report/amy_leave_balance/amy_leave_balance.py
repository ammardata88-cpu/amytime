import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate


def execute(filters=None):
	filters = frappe._dict(filters or {})
	on_date = getdate(filters.on_date or nowdate())
	emp_filters = {"employment_status": ["!=", "Terminated"]}
	if filters.department:
		emp_filters["department"] = filters.department
	if filters.employee:
		emp_filters["name"] = filters.employee
	employees = frappe.get_all("Amy Employee", filters=emp_filters, fields=["name", "full_name", "department"],
							   order_by="full_name asc", limit_page_length=0)
	types = frappe.get_all("Amy Leave Type", filters={"is_balance_based": 1, "is_active": 1}, pluck="name")
	if filters.leave_type:
		types = [t for t in types if t == filters.leave_type]
	ledger = frappe.get_all(
		"Amy Leave Ledger Entry",
		filters={"posting_date": ["<=", on_date], "employee": ["in", [e.name for e in employees] or [""]]},
		fields=["employee", "leave_type", "entry_type", "days"], limit_page_length=0,
	)
	totals: dict[tuple, dict] = {}
	for row in ledger:
		t = totals.setdefault((row.employee, row.leave_type), {"added": 0.0, "used": 0.0})
		if row.days >= 0:
			t["added"] += flt(row.days)
		else:
			t["used"] += -flt(row.days)
	data = []
	for e in employees:
		for lt in types:
			t = totals.get((e.name, lt), {"added": 0.0, "used": 0.0})
			data.append({"employee": e.name, "employee_name": e.full_name, "department": e.department,
						 "leave_type": lt, "added": t["added"], "used": t["used"], "balance": t["added"] - t["used"]})
	return get_columns(), data


def get_columns():
	return [
		{"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Amy Employee", "width": 110},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 170},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Amy Department", "width": 130},
		{"fieldname": "leave_type", "label": _("Leave Type"), "fieldtype": "Link", "options": "Amy Leave Type", "width": 140},
		{"fieldname": "added", "label": _("Allocated"), "fieldtype": "Float", "precision": 2, "width": 100},
		{"fieldname": "used", "label": _("Used / Expired"), "fieldtype": "Float", "precision": 2, "width": 110},
		{"fieldname": "balance", "label": _("Balance"), "fieldtype": "Float", "precision": 2, "width": 100},
	]
