import frappe
from frappe import _
from frappe.utils import get_first_day, getdate, nowdate


def execute(filters=None):
	filters = frappe._dict(filters or {})
	from_date = getdate(filters.from_date or get_first_day(nowdate()))
	to_date = getdate(filters.to_date or nowdate())
	if to_date < from_date:
		frappe.throw(_("To Date cannot be before From Date."))

	query_filters = {"date": ["between", [from_date, to_date]]}
	for key in ("employee", "department", "status"):
		if filters.get(key):
			query_filters[key] = filters[key]

	data = frappe.get_all(
		"Amy Daily Record",
		filters=query_filters,
		fields=[
			"date", "weekday", "employee", "employee_name", "department", "status", "shift_start", "shift_end",
			"first_in", "last_out", "worked_hours", "late_minutes", "early_leave_minutes",
			"permission_minutes", "overtime_minutes",
		],
		order_by="date desc, employee_name asc",
		limit_page_length=0,
	)
	return get_columns(), data


def get_columns():
	return [
		{"fieldname": "date", "label": _("Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "weekday", "label": _("Day"), "fieldtype": "Data", "width": 90},
		{"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Amy Employee", "width": 120},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Amy Department", "width": 120},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 90},
		{"fieldname": "shift_start", "label": _("Shift Start"), "fieldtype": "Time", "width": 90},
		{"fieldname": "shift_end", "label": _("Shift End"), "fieldtype": "Time", "width": 90},
		{"fieldname": "first_in", "label": _("First Check-in"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "last_out", "label": _("Last Check-out"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "worked_hours", "label": _("Worked Hours"), "fieldtype": "Float", "precision": 2, "width": 100},
		{"fieldname": "late_minutes", "label": _("Late Minutes"), "fieldtype": "Int", "width": 100},
		{"fieldname": "early_leave_minutes", "label": _("Early-leave Minutes"), "fieldtype": "Int", "width": 130},
		{"fieldname": "permission_minutes", "label": _("Permission Minutes"), "fieldtype": "Int", "width": 120},
		{"fieldname": "overtime_minutes", "label": _("Approved Overtime (min)"), "fieldtype": "Int", "width": 150},
	]
