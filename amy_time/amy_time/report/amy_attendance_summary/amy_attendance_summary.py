import frappe
from frappe import _
from frappe.utils import flt, get_first_day, getdate, nowdate


def execute(filters=None):
	filters = frappe._dict(filters or {})
	filters.from_date = getdate(filters.from_date or get_first_day(nowdate()))
	filters.to_date = getdate(filters.to_date or nowdate())
	if filters.to_date < filters.from_date:
		frappe.throw(_("To Date cannot be before From Date."))
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Amy Employee", "width": 130},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 170},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Amy Department", "width": 130},
		{"fieldname": "present_days", "label": _("Present"), "fieldtype": "Int", "width": 80},
		{"fieldname": "late_days", "label": _("Late"), "fieldtype": "Int", "width": 70},
		{"fieldname": "absent_days", "label": _("Absent"), "fieldtype": "Int", "width": 80},
		{"fieldname": "incomplete_days", "label": _("Incomplete"), "fieldtype": "Int", "width": 90},
		{"fieldname": "leave_days", "label": _("On Leave"), "fieldtype": "Int", "width": 85},
		{"fieldname": "off_days", "label": _("Off Day"), "fieldtype": "Int", "width": 80},
		{"fieldname": "worked_hours", "label": _("Worked Hours"), "fieldtype": "Float", "precision": 2, "width": 110},
		{"fieldname": "late_minutes", "label": _("Late Minutes"), "fieldtype": "Int", "width": 105},
		{"fieldname": "early_leave_minutes", "label": _("Early-leave Minutes"), "fieldtype": "Int", "width": 140},
		{"fieldname": "permission_minutes", "label": _("Permission Minutes"), "fieldtype": "Int", "width": 130},
		{"fieldname": "overtime_minutes", "label": _("Approved Overtime (min)"), "fieldtype": "Int", "width": 160},
	]


def get_data(filters):
	conditions, values = ["dr.`date` between %(from_date)s and %(to_date)s"], {
		"from_date": filters.from_date,
		"to_date": filters.to_date,
	}
	if filters.get("employee"):
		conditions.append("dr.employee = %(employee)s")
		values["employee"] = filters.employee
	if filters.get("department"):
		conditions.append("dr.department = %(department)s")
		values["department"] = filters.department

	rows = frappe.db.sql(
		f"""
		select
			dr.employee,
			max(dr.employee_name) as employee_name,
			max(dr.department) as department,
			sum(case when dr.status in ('Present', 'Late') then 1 else 0 end) as present_days,
			sum(case when dr.status = 'Late' then 1 else 0 end) as late_days,
			sum(case when dr.status = 'Absent' then 1 else 0 end) as absent_days,
			sum(case when dr.status = 'Incomplete' then 1 else 0 end) as incomplete_days,
			sum(case when dr.status = 'On Leave' then 1 else 0 end) as leave_days,
			sum(case when dr.status = 'Off Day' then 1 else 0 end) as off_days,
			sum(coalesce(dr.worked_hours, 0)) as worked_hours,
			sum(coalesce(dr.late_minutes, 0)) as late_minutes,
			sum(coalesce(dr.early_leave_minutes, 0)) as early_leave_minutes,
			sum(coalesce(dr.permission_minutes, 0)) as permission_minutes,
			sum(coalesce(dr.overtime_minutes, 0)) as overtime_minutes
		from `tabAmy Daily Record` dr
		where {" and ".join(conditions)}
		group by dr.employee
		order by employee_name
		""",
		values,
		as_dict=True,
	)
	for r in rows:
		r["worked_hours"] = flt(r["worked_hours"], 2)
	return rows
