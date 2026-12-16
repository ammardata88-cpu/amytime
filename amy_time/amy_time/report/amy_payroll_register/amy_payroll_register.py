import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	query = {"status": ["!=", "Cancelled"]}
	if filters.payroll_run:
		query["payroll_run"] = filters.payroll_run
	if filters.from_date and filters.to_date:
		query["start_date"] = [">=", filters.from_date]
		query["end_date"] = ["<=", filters.to_date]
	for key in ("employee", "department", "status"):
		if filters.get(key):
			query[key] = filters[key]
	slips = frappe.get_all(
		"Amy Salary Slip", filters=query, order_by="start_date desc, employee_name asc", limit_page_length=0,
		fields=["name", "employee", "employee_name", "department", "start_date", "end_date", "status",
				"gross_pay", "total_deductions", "net_pay", "employer_gosi", "bank_name", "iban"],
	)
	gosi = {}
	if slips:
		for row in frappe.get_all(
			"Amy Salary Slip Line",
			filters={"parent": ["in", [s.name for s in slips]], "category": "gosi", "type": "Deduction"},
			fields=["parent", "amount"], limit_page_length=0, parent_doctype="Amy Salary Slip",
		):
			gosi[row.parent] = gosi.get(row.parent, 0) + flt(row.amount)
	for s in slips:
		s["employee_gosi"] = gosi.get(s.name, 0)
	return get_columns(), slips


def get_columns():
	return [
		{"fieldname": "name", "label": _("Slip"), "fieldtype": "Link", "options": "Amy Salary Slip", "width": 130},
		{"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Amy Employee", "width": 100},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Amy Department", "width": 120},
		{"fieldname": "start_date", "label": _("From"), "fieldtype": "Date", "width": 95},
		{"fieldname": "end_date", "label": _("To"), "fieldtype": "Date", "width": 95},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 90},
		{"fieldname": "gross_pay", "label": _("Gross Pay"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "employee_gosi", "label": _("Employee Insurance"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "total_deductions", "label": _("Total Deductions"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "net_pay", "label": _("Net Pay"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "employer_gosi", "label": _("Employer Insurance Share"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "bank_name", "label": _("Bank"), "fieldtype": "Data", "width": 110},
		{"fieldname": "iban", "label": _("IBAN"), "fieldtype": "Data", "width": 190},
	]
