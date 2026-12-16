import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate


def execute(filters=None):
	filters = frappe._dict(filters or {})
	horizon = getdate(filters.until or add_days(nowdate(), cint(filters.days) or 60))
	today = getdate(nowdate())
	staff = {e.name: e for e in frappe.get_all(
		"Amy Employee", filters={"employment_status": ["!=", "Terminated"]},
		fields=["name", "full_name", "department", "id_expiry", "insurance_expiry", "probation_end"],
		limit_page_length=0)}
	if filters.department:
		staff = {k: v for k, v in staff.items() if v.department == filters.department}
	rows = []

	def add(employee, what, number, expiry):
		if employee in staff and expiry and getdate(expiry) <= horizon:
			e = staff[employee]
			days = (getdate(expiry) - today).days
			rows.append({"employee": employee, "employee_name": e.full_name, "department": e.department,
						 "document": what, "number": number, "expiry": expiry, "days_left": days})

	for e in staff.values():
		add(e.name, _("ID / residency"), None, e.id_expiry)
		add(e.name, _("Health insurance"), None, e.insurance_expiry)
		if e.probation_end and getdate(e.probation_end) >= today:
			add(e.name, _("Probation period"), None, e.probation_end)
	for d in frappe.get_all("Amy Employee Document", filters={"parenttype": "Amy Employee"},
							fields=["parent", "doc_type", "doc_number", "expiry_date"], limit_page_length=0,
							parent_doctype="Amy Employee"):
		add(d.parent, _(d.doc_type), d.doc_number, d.expiry_date)
	for c in frappe.get_all("Amy Employment Contract", filters={"status": "Active", "end_date": ["is", "set"]},
							fields=["employee", "name", "end_date"], limit_page_length=0):
		add(c.employee, _("Employment contract"), c.name, c.end_date)
	rows.sort(key=lambda r: getdate(r["expiry"]))
	return get_columns(), rows


def get_columns():
	return [
		{"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Amy Employee", "width": 110},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 170},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Amy Department", "width": 130},
		{"fieldname": "document", "label": _("Document"), "fieldtype": "Data", "width": 160},
		{"fieldname": "number", "label": _("Number"), "fieldtype": "Data", "width": 130},
		{"fieldname": "expiry", "label": _("Expires On"), "fieldtype": "Date", "width": 110},
		{"fieldname": "days_left", "label": _("Days Left"), "fieldtype": "Int", "width": 90},
	]
