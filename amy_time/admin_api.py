"""Backend of the external HR screen (/amy-hr).

A thin, generic, *permission-checked* layer over the Amy Time DocTypes: every read and write goes through
Frappe's own permission system, so HR User / HR Manager keep exactly the rights they have in Desk.
The browser never talks to the database directly and can only reach DocTypes of the "Amy Time" module.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate

ADMIN_ROLES = {"System Manager", "HR Manager", "HR User"}
MODULE = "Amy Time"
PAGE_SIZE_MAX = 200

# ---------------------------------------------------------------------------
# navigation
# ---------------------------------------------------------------------------
GROUPS = [
	("People", "users", [
		"Amy Employee", "Amy Registration Request", "Amy Device", "Amy Department", "Amy Designation",
		"Amy Custody Item",
	]),
	("Attendance", "clock", [
		"Amy Daily Record", "Amy Punch", "Amy Rejected Punch", "Amy Attendance Request",
		"Amy Checkout Request", "Amy Time Change", "Amy Overtime Request", "Amy Justification",
		"Amy Leave Permission",
	]),
	("Leave", "calendar", [
		"Amy Leave Request", "Amy Leave Allocation", "Amy Leave Type", "Amy Holiday List",
		"Amy Leave Ledger Entry",
	]),
	("Payroll", "wallet", [
		"Amy Payroll Run", "Amy Salary Slip", "Amy Employment Contract", "Amy Salary Structure",
		"Amy Salary Component", "Amy Employee Advance", "Amy Penalty", "Amy Additional Salary",
	]),
	("Recruitment & Performance", "briefcase", [
		"Amy End of Service", "Amy Job Opening", "Amy Job Applicant", "Amy Performance Appraisal",
	]),
	("Setup", "settings", [
		"Amy Location", "Amy Location Group", "Amy Shift Plan", "Amy Time Settings", "Amy HR Settings",
		"Amy Notification",
	]),
]

REPORTS = {
	"Amy Daily Attendance": [
		{"fieldname": "from_date", "label": "From", "fieldtype": "Date", "reqd": 1, "default": "-7d"},
		{"fieldname": "to_date", "label": "To", "fieldtype": "Date", "reqd": 1, "default": "today"},
		{"fieldname": "department", "label": "Department", "fieldtype": "Link", "options": "Amy Department"},
		{"fieldname": "employee", "label": "Employee", "fieldtype": "Link", "options": "Amy Employee"},
		{"fieldname": "status", "label": "Status", "fieldtype": "Select",
		 "options": "\nPresent\nLate\nIncomplete\nAbsent\nOff Day\nOn Leave"},
	],
	"Amy Attendance Summary": [
		{"fieldname": "from_date", "label": "From", "fieldtype": "Date", "reqd": 1, "default": "month_start"},
		{"fieldname": "to_date", "label": "To", "fieldtype": "Date", "reqd": 1, "default": "today"},
		{"fieldname": "department", "label": "Department", "fieldtype": "Link", "options": "Amy Department"},
		{"fieldname": "employee", "label": "Employee", "fieldtype": "Link", "options": "Amy Employee"},
	],
	"Amy Leave Balance": [
		{"fieldname": "on_date", "label": "As On", "fieldtype": "Date", "default": "today"},
		{"fieldname": "department", "label": "Department", "fieldtype": "Link", "options": "Amy Department"},
		{"fieldname": "employee", "label": "Employee", "fieldtype": "Link", "options": "Amy Employee"},
		{"fieldname": "leave_type", "label": "Leave Type", "fieldtype": "Link", "options": "Amy Leave Type"},
	],
	"Amy Payroll Register": [
		{"fieldname": "payroll_run", "label": "Payroll Run", "fieldtype": "Link", "options": "Amy Payroll Run"},
		{"fieldname": "from_date", "label": "From", "fieldtype": "Date"},
		{"fieldname": "to_date", "label": "To", "fieldtype": "Date"},
		{"fieldname": "department", "label": "Department", "fieldtype": "Link", "options": "Amy Department"},
		{"fieldname": "employee", "label": "Employee", "fieldtype": "Link", "options": "Amy Employee"},
		{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": "\nDraft\nApproved\nPaid"},
	],
	"Amy Expiring Documents": [
		{"fieldname": "days", "label": "Within (days)", "fieldtype": "Int", "default": 60},
		{"fieldname": "department", "label": "Department", "fieldtype": "Link", "options": "Amy Department"},
	],
}

# Buttons that call a whitelisted controller method.  `when` limits them to a status; `prompt` asks for inputs.
ACTIONS = {
	"Amy Employee": [
		{"method": "regenerate_activation_code", "label": "New activation code", "confirm": 1},
		{"method": "reset_password", "label": "Reset password", "confirm": 1},
		{"method": "reset_face", "label": "Reset face", "confirm": 1},
		{"method": "unlock", "label": "Unlock account"},
	],
	"Amy Daily Record": [{"method": "recalculate", "label": "Recalculate"}],
	# runs on the form's *unsaved* data and hands the changed document back (no save)
	"Amy Employment Contract": [
		{"method": "fill_from_structure", "label": "Fill From Structure", "draft": 1, "when": ["Draft"],
		 "prompt": [{"fieldname": "basic", "label": "Basic Salary", "fieldtype": "Currency", "reqd": 1}]},
	],
	"Amy Job Applicant": [{"method": "create_employee", "label": "Create employee", "confirm": 1,
						   "when": ["Interview", "Offer", "Hired"]}],
	"Amy Payroll Run": [
		{"method": "generate_slips", "label": "Generate slips", "when": ["Draft", "Slips Generated"]},
		{"method": "approve", "label": "Approve", "when": ["Slips Generated"], "confirm": 1},
		{"method": "mark_paid", "label": "Mark as paid", "when": ["Approved"],
		 "prompt": [{"fieldname": "payment_date", "label": "Payment Date", "fieldtype": "Date"}]},
		{"method": "cancel_run", "label": "Cancel", "when": ["Draft", "Slips Generated", "Approved"], "confirm": 1},
	],
	"Amy Registration Request": [
		{"method": "approve", "label": "Approve", "when": ["Pending"],
		 "prompt": [{"fieldname": "ignore_duplicate", "label": "Approve even if the face looks like another employee", "fieldtype": "Check"}]},
		{"method": "reject", "label": "Reject", "when": ["Pending"],
		 "prompt": [{"fieldname": "reason", "label": "Reason", "fieldtype": "Small Text"}]},
	],
	"Amy Rejected Punch": [
		{"method": "accept", "label": "Accept punch", "confirm": 1, "field": "review_status", "when": ["Open"]},
		{"method": "dismiss", "label": "Dismiss", "field": "review_status", "when": ["Open"]},
	],
}

# Plain status changes offered as buttons (only when the DocType's `status` Select really has the value).
QUICK_STATUSES = [
	"Approved", "Rejected", "Cancelled", "Paid", "Hired", "Closed", "Completed", "Active", "Ended", "Blocked",
	"Screening", "Interview", "Offer", "On Hold", "Submitted", "Acknowledged",
]
QUICK_STATUS_DOCTYPES = {
	"Amy Leave Request", "Amy Attendance Request", "Amy Checkout Request", "Amy Time Change",
	"Amy Overtime Request", "Amy Justification", "Amy Leave Permission", "Amy Penalty", "Amy Employee Advance",
	"Amy Additional Salary", "Amy End of Service", "Amy Job Opening", "Amy Performance Appraisal",
	"Amy Device", "Amy Employment Contract", "Amy Salary Slip", "Amy Job Applicant", "Amy Leave Allocation",
}
QUICK_STATUS_BLOCKED = {  # never offered as a click: they are driven by the payroll run
	("Amy Salary Slip", "Approved"), ("Amy Salary Slip", "Paid"), ("Amy Salary Slip", "Cancelled"),
}

EXTERNAL_LINKS = {"Company", "Account", "Cost Center", "User", "Employee"}
LAYOUT = {"Section Break", "Column Break", "Tab Break"}
SKIP_TYPES = {"HTML", "Button", "Image", "Heading", "Fold"}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _guard():
	if frappe.session.user == "Guest" or not (ADMIN_ROLES & set(frappe.get_roles())):
		frappe.throw(_("You are not permitted to use the HR screen."), frappe.PermissionError)


def _set_lang(lang=None):
	lang = (lang or "").strip().lower()
	if lang in ("ar", "en"):
		frappe.local.lang = lang


def _doctypes() -> dict:
	cache = frappe.cache()
	names = cache.get_value("amy_admin_doctypes")
	if not names:
		names = frappe.get_all("DocType", filters={"module": MODULE, "istable": 0}, pluck="name")
		cache.set_value("amy_admin_doctypes", names, expires_in_sec=300)
	return {n: 1 for n in names}


def _check_dt(doctype: str, ptype: str = "read") -> None:
	_guard()
	if doctype not in _doctypes():
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	if not frappe.has_permission(doctype, ptype):
		frappe.throw(_("You are not permitted to access {0}.").format(_(doctype)), frappe.PermissionError)


def _options(field) -> list:
	return [o for o in (field.options or "").split("\n")]


def _field_meta(df) -> dict | None:
	if df.fieldtype in SKIP_TYPES:
		return None
	out = {
		"fieldname": df.fieldname, "label": _(df.label) if df.label else "", "fieldtype": df.fieldtype,
		"reqd": cint(df.reqd), "read_only": cint(df.read_only), "hidden": cint(df.hidden),
		"in_list_view": cint(df.in_list_view), "description": _(df.description) if df.description else "",
		"depends_on": df.depends_on or "", "default": df.default, "precision": df.precision,
		"fetch_from": df.fetch_from or "", "set_only_once": cint(df.set_only_once),
		"in_standard_filter": cint(df.in_standard_filter),
	}
	if df.fieldtype == "Select":
		out["options"] = [{"value": o, "label": _(o) if o else ""} for o in _options(df)]
	elif df.fieldtype in ("Link", "Table", "Dynamic Link", "Table MultiSelect"):
		out["options"] = df.options
	elif df.fieldtype in ("Attach", "Attach Image"):
		out["options"] = ""
	return out


def _fields(meta) -> list:
	out = []
	for df in meta.fields:
		if df.fieldtype in LAYOUT:
			out.append({
				"fieldname": df.fieldname or "", "fieldtype": df.fieldtype,
				"label": _(df.label) if df.label else "", "depends_on": df.depends_on or "",
				"hidden": cint(df.hidden), "collapsible": cint(df.collapsible),
			})
			continue
		fm = _field_meta(df)
		if fm and not fm["hidden"]:
			out.append(fm)
	return out


def _status_field(meta) -> str | None:
	for name in ("status", "review_status"):
		df = meta.get_field(name)
		if df and df.fieldtype == "Select":
			return name
	return None


def _status_options(meta) -> list:
	name = _status_field(meta)
	return [o for o in _options(meta.get_field(name)) if o] if name else []


def _actions(doctype: str, meta) -> list:
	out = []
	for a in ACTIONS.get(doctype, []):
		out.append({**a, "label": _(a["label"]), "field": a.get("field") or "status", "prompt": [
			{**p, "label": _(p["label"])} for p in a.get("prompt", [])
		]})
	if doctype in QUICK_STATUS_DOCTYPES:
		for st in _status_options(meta):
			if st in QUICK_STATUSES and (doctype, st) not in QUICK_STATUS_BLOCKED:
				out.append({"status": st, "label": _(st), "confirm": 1 if st in ("Cancelled", "Rejected", "Paid") else 0})
	return out


def _perms(doctype: str) -> dict:
	return {p: int(bool(frappe.has_permission(doctype, p))) for p in ("read", "write", "create", "delete")}


def _doc_dict(doc) -> dict:
	data = doc.as_dict(no_nulls=False, convert_dates_to_str=True)
	for key in ("_user_tags", "_comments", "_assign", "_liked_by", "idx"):
		data.pop(key, None)
	return data


def _json(value):
	return frappe.parse_json(value) if isinstance(value, str) else (value or {})


# ---------------------------------------------------------------------------
# endpoints
# ---------------------------------------------------------------------------
@frappe.whitelist()
def bootstrap(lang=None):
	"""Who is signed in, what they may open."""
	_guard()
	_set_lang(lang)
	groups = []
	for label, icon, doctypes in GROUPS:
		items = []
		for dt in doctypes:
			if dt in _doctypes() and frappe.has_permission(dt, "read"):
				meta = frappe.get_meta(dt)
				items.append({"doctype": dt, "label": _(dt), "single": cint(meta.issingle)})
		if items:
			groups.append({"key": label, "label": _(label), "icon": icon, "items": items})
	reports = [
		{"name": name, "label": _(name)}
		for name in REPORTS
		if frappe.db.exists("Report", name) and frappe.has_permission("Report", "read", doc=name)
	]
	return {
		"user": {
			"name": frappe.session.user,
			"full_name": frappe.utils.get_fullname(frappe.session.user),
			"roles": sorted(ADMIN_ROLES & set(frappe.get_roles())),
		},
		"lang": frappe.local.lang,
		"groups": groups,
		"reports": reports,
		"today": nowdate(),
	}


@frappe.whitelist()
def meta(doctype, lang=None):
	_check_dt(doctype)
	_set_lang(lang)
	m = frappe.get_meta(doctype)
	fields = _fields(m)
	data_fields = [f for f in fields if f["fieldtype"] not in LAYOUT]
	cols = [f["fieldname"] for f in data_fields
			if f["in_list_view"] and f["fieldtype"] not in ("Table", "Text Editor", "Long Text", "Text")]
	if not cols:
		cols = [f["fieldname"] for f in data_fields
				if f["fieldtype"] not in ("Table", "Text Editor", "Long Text", "Text", "Small Text")][:4]
	sfield = _status_field(m)
	if sfield and sfield not in cols:
		cols.append(sfield)
	children = {}
	for f in data_fields:
		if f["fieldtype"] == "Table" and f["options"] in frappe.get_all(
			"DocType", {"module": MODULE, "istable": 1}, pluck="name"
		):
			cm = frappe.get_meta(f["options"])
			children[f["fieldname"]] = {"doctype": f["options"], "fields": [
				c for c in _fields(cm) if c["fieldtype"] not in LAYOUT
			]}
	search = [m.title_field] if m.title_field else []
	search += [f["fieldname"] for f in data_fields if f["fieldtype"] in ("Data",) and f["fieldname"] not in search][:3]
	filters = [f["fieldname"] for f in data_fields if f["in_standard_filter"]]
	return {
		"doctype": doctype, "label": _(doctype), "single": cint(m.issingle), "title_field": m.title_field,
		"fields": fields, "list_columns": cols, "search_fields": search, "filter_fields": filters,
		"status_field": _status_field(m), "status_options": [{"value": o, "label": _(o)} for o in _status_options(m)],
		"actions": _actions(doctype, m), "permissions": _perms(doctype), "children": children,
		"sort_field": m.sort_field or "modified", "sort_order": m.sort_order or "DESC",
		"autoname": m.autoname or "",
	}


@frappe.whitelist()
def list_docs(doctype, filters=None, search=None, page=1, page_size=25, order_by=None, lang=None):
	_check_dt(doctype)
	_set_lang(lang)
	m = frappe.get_meta(doctype)
	if m.issingle:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	page, page_size = max(cint(page), 1), min(max(cint(page_size), 1), PAGE_SIZE_MAX)
	flt_ = _json(filters)
	valid = {f.fieldname for f in m.fields} | {"name", "creation", "modified", "owner"}
	clean = {k: v for k, v in flt_.items() if k in valid and v not in (None, "")}
	cols = [f.fieldname for f in m.fields if f.in_list_view and f.fieldtype not in LAYOUT
			and f.fieldtype not in ("Table", "Text", "Long Text", "Text Editor")]
	if m.title_field and m.title_field not in cols:
		cols.insert(0, m.title_field)
	sfield = _status_field(m)
	if sfield and sfield not in cols:
		cols.append(sfield)
	fields = list(dict.fromkeys(["name", *cols, "modified"]))
	or_filters = None
	if search:
		txt = f"%{search.strip()}%"
		keys = {"name"}
		if m.title_field:
			keys.add(m.title_field)
		keys |= {f.fieldname for f in m.fields if f.fieldtype == "Data" and f.fieldname in fields}
		or_filters = [[doctype, k, "like", txt] for k in keys]
	order = "modified desc"
	if order_by:
		field, _sep, direction = str(order_by).partition(" ")
		if field in valid and direction.lower() in ("asc", "desc", ""):
			order = f"`{field}` {direction.lower() or 'asc'}"
	rows = frappe.get_list(
		doctype, fields=fields, filters=clean, or_filters=or_filters, order_by=order,
		limit_start=(page - 1) * page_size, limit_page_length=page_size,
	)
	total = len(frappe.get_list(doctype, filters=clean, or_filters=or_filters, pluck="name",
								limit_page_length=100000))
	return {"rows": rows, "total": total, "page": page, "page_size": page_size, "columns": cols}


@frappe.whitelist()
def get_doc(doctype, name=None, lang=None):
	_check_dt(doctype)
	_set_lang(lang)
	m = frappe.get_meta(doctype)
	name = doctype if m.issingle else name
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	return {"doc": _doc_dict(doc), "permissions": _perms(doctype)}


@frappe.whitelist()
def new_doc(doctype, defaults=None, lang=None):
	"""A blank document with the DocType's defaults, so the form starts filled in."""
	_check_dt(doctype, "create")
	_set_lang(lang)
	doc = frappe.new_doc(doctype)
	for k, v in _json(defaults).items():
		if doc.meta.has_field(k):
			doc.set(k, v)
	return {"doc": _doc_dict(doc)}


@frappe.whitelist(methods=["POST"])
def save_doc(doctype, doc, lang=None):
	data = _json(doc)
	_set_lang(lang)
	m = frappe.get_meta(doctype) if doctype in _doctypes() else None
	if not m:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	data["doctype"] = doctype
	data.pop("__islocal", None)
	for key in ("owner", "creation", "modified_by"):
		if data.get("name") and frappe.db.exists(doctype, data["name"]):
			data.pop(key, None)
	exists = bool(data.get("name")) and (m.issingle or frappe.db.exists(doctype, data["name"]))
	if exists:
		_check_dt(doctype, "write")
		current = frappe.get_doc(doctype, data["name"] if not m.issingle else doctype)
		current.check_permission("write")
		current.update({k: v for k, v in data.items() if k not in ("name", "doctype")})
		if data.get("modified"):
			current.modified = data["modified"]  # makes Frappe detect a concurrent edit
		current.save()
		saved = current
	else:
		_check_dt(doctype, "create")
		if m.autoname != "prompt":
			data.pop("name", None)
		saved = frappe.get_doc(data)
		saved.insert()
	return {"doc": _doc_dict(frappe.get_doc(doctype, saved.name))}


@frappe.whitelist(methods=["POST"])
def delete_doc(doctype, name):
	_check_dt(doctype, "delete")
	frappe.delete_doc(doctype, name)
	return {"ok": 1}


@frappe.whitelist(methods=["POST"])
def run_action(doctype, name, method=None, status=None, args=None, lang=None):
	"""Run a registered controller method, or move the document to a new status."""
	_check_dt(doctype, "write")
	_set_lang(lang)
	m = frappe.get_meta(doctype)
	spec = None
	if status:
		allowed = doctype in QUICK_STATUS_DOCTYPES and status in QUICK_STATUSES \
			and status in _status_options(m) and (doctype, status) not in QUICK_STATUS_BLOCKED
		if not allowed:
			frappe.throw(_("This status change is not allowed from here."), frappe.PermissionError)
	else:
		spec = next((a for a in ACTIONS.get(doctype, []) if a["method"] == method), None)
		if not spec:
			frappe.throw(_("Unknown action."), frappe.PermissionError)
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("write")
	result = None
	if status:
		doc.status = status
		doc.save()
	else:
		if spec.get("when") and doc.get(spec.get("field") or "status") not in spec["when"]:
			frappe.throw(_("This action is not available in the current status."))
		bound = getattr(doc, method, None)
		fn = getattr(bound, "__func__", bound)
		if not callable(fn) or fn not in frappe.whitelisted:  # is_whitelisted() raises, it does not return a flag
			frappe.throw(_("Unknown action."), frappe.PermissionError)
		allowed_args = {p["fieldname"] for p in spec.get("prompt", [])}
		kwargs = {k: v for k, v in _json(args).items() if k in allowed_args}
		result = bound(**kwargs)
	return {"result": frappe.parse_json(frappe.as_json(result)) if result is not None else None,
			"doc": _doc_dict(frappe.get_doc(doctype, name))}


@frappe.whitelist(methods=["POST"])
def call_draft(doctype, doc, method, args=None, lang=None):
	"""Run a registered `draft` method on unsaved form data and return the resulting document (nothing is stored)."""
	_check_dt(doctype, "write")
	_set_lang(lang)
	spec = next((a for a in ACTIONS.get(doctype, []) if a["method"] == method and a.get("draft")), None)
	if not spec:
		frappe.throw(_("Unknown action."), frappe.PermissionError)
	data = _json(doc)
	data["doctype"] = doctype
	if data.get("name") and frappe.db.exists(doctype, data["name"]):
		current = frappe.get_doc(doctype, data["name"])
		current.check_permission("write")
		current.update({k: v for k, v in data.items() if k not in ("name", "doctype")})
		target = current
	else:
		data.pop("name", None)
		target = frappe.get_doc(data)
	bound = getattr(target, method, None)
	fn = getattr(bound, "__func__", bound)
	if not callable(fn) or fn not in frappe.whitelisted:
		frappe.throw(_("Unknown action."), frappe.PermissionError)
	allowed_args = {p["fieldname"] for p in spec.get("prompt", [])}
	bound(**{k: v for k, v in _json(args).items() if k in allowed_args})
	frappe.db.rollback()  # nothing from a draft call may be persisted
	return {"doc": _doc_dict(target)}


@frappe.whitelist()
def search_link(doctype, txt="", filters=None):
	_guard()
	if doctype not in _doctypes() and doctype not in EXTERNAL_LINKS:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	from frappe.desk.search import search_link as _search

	rows = _search(doctype, txt or "", filters=_json(filters) or None, page_length=15) or []
	return [{"value": r.get("value"), "description": r.get("description") or ""} for r in rows]


@frappe.whitelist()
def fetch_fields(doctype, name, fields):
	"""Values the form copies from a chosen link (employee -> employee_name, ...)."""
	_guard()
	if doctype not in _doctypes() or not name:
		return {}
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	out = {}
	for f in (_json(fields) or [])[:20]:
		df = doc.meta.get_field(f)
		if df and df.fieldtype not in ("Table", "Table MultiSelect", *LAYOUT):
			out[f] = doc.get(f)
	return out


@frappe.whitelist()
def link_titles(pairs):
	"""[[doctype, name], ...] -> {"doctype::name": title}, for showing employee names instead of ids."""
	_guard()
	out = {}
	for dt, name in (_json(pairs) or [])[:200]:
		if not name or (dt not in _doctypes()):
			continue
		field = frappe.get_meta(dt).title_field
		if field and frappe.has_permission(dt, "read"):
			out[f"{dt}::{name}"] = frappe.db.get_value(dt, name, field) or ""
	return out


@frappe.whitelist()
def employee_overview(employee, lang=None):
	"""Leave balances + recent payslips + open items for the employee page."""
	_check_dt("Amy Employee")
	_set_lang(lang)
	doc = frappe.get_doc("Amy Employee", employee)
	doc.check_permission("read")
	summary = doc.leave_summary() if frappe.has_permission("Amy Leave Type", "read") else []
	slips = []
	if frappe.has_permission("Amy Salary Slip", "read"):
		slips = frappe.get_list(
			"Amy Salary Slip", filters={"employee": employee},
			fields=["name", "start_date", "end_date", "gross_pay", "total_deductions", "net_pay", "status"],
			order_by="start_date desc", limit_page_length=6,
		)
		for row in slips:
			row["status_label"] = _(row.status)
	return {"leave": summary, "slips": slips}


def _report_filters(raw):
	out = {}
	for k, v in _json(raw).items():
		if v in (None, ""):
			continue
		out[k] = v
	return out


@frappe.whitelist()
def report_meta(name, lang=None):
	_guard()
	_set_lang(lang)
	if name not in REPORTS:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	today = getdate(nowdate())
	defaults = {"today": str(today), "-7d": str(add_days(today, -7)), "month_start": str(today.replace(day=1))}
	fields = []
	for f in REPORTS[name]:
		f = dict(f)
		f["label"] = _(f["label"])
		if f.get("default") in defaults:
			f["default"] = defaults[f["default"]]
		if f["fieldtype"] == "Select":
			f["options"] = [{"value": o, "label": _(o) if o else ""} for o in f["options"].split("\n")]
		fields.append(f)
	return {"name": name, "label": _(name), "filters": fields}


@frappe.whitelist()
def run_report(name, filters=None, lang=None):
	_guard()
	_set_lang(lang)
	if name not in REPORTS:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	from frappe.desk.query_report import run

	res = run(name, filters=_report_filters(filters), user=frappe.session.user)
	cols = []
	for c in res.get("columns", []):
		if isinstance(c, str):
			label, _sep, rest = c.partition(":")
			cols.append({"label": label, "fieldname": label, "fieldtype": (rest or "Data").split("/")[0].split(":")[0]})
		else:
			cols.append({"label": c.get("label"), "fieldname": c.get("fieldname"),
						 "fieldtype": c.get("fieldtype", "Data"), "options": c.get("options")})
	return {"columns": cols, "rows": res.get("result", [])[:5000], "message": res.get("message")}


@frappe.whitelist()
def dashboard(lang=None):
	_guard()
	_set_lang(lang)
	today = getdate(nowdate())

	def count(dt, filters=None):
		if dt not in _doctypes() or not frappe.has_permission(dt, "read"):
			return None
		try:
			return len(frappe.get_list(dt, filters=filters or {}, pluck="name", limit_page_length=100000))
		except Exception:
			return None

	def tile(key, dt, label, filters=None, tone="", route=None):
		n = count(dt, filters)
		if n is None:
			return None
		return {"key": key, "doctype": dt, "label": _(label), "value": n, "tone": tone, "filters": filters or {},
				"route": route}

	tiles = [
		tile("employees", "Amy Employee", "Active employees", {"employment_status": "Active"}),
		tile("pending_leave", "Amy Leave Request", "Pending leave requests", {"status": "Pending"}, "warn"),
		tile("pending_reg", "Amy Registration Request", "Pending registrations", {"status": "Pending"}, "warn"),
		tile("pending_att", "Amy Attendance Request", "Pending attendance requests", {"status": "Pending"}, "warn"),
		tile("pending_ot", "Amy Overtime Request", "Pending overtime", {"status": "Pending"}, "warn"),
		tile("rejected", "Amy Rejected Punch", "Rejected punches to review", {"review_status": "Open"}, "bad"),
		tile("draft_runs", "Amy Payroll Run", "Payroll runs in progress", {"status": ["in", ["Draft", "Approved"]]}),
		tile("contracts_ending", "Amy Employment Contract", "Contracts ending in 30 days",
			 {"status": "Active", "end_date": ["between", [str(today), str(add_days(today, 30))]]}, "warn"),
	]
	attendance = None
	if frappe.has_permission("Amy Daily Record", "read"):
		rows = frappe.get_list("Amy Daily Record", filters={"date": str(today)}, fields=["status"],
							   limit_page_length=100000)
		attendance = {}
		for r in rows:
			attendance[r.status] = attendance.get(r.status, 0) + 1
	recent = []
	if frappe.has_permission("Amy Leave Request", "read"):
		recent = frappe.get_list(
			"Amy Leave Request", filters={"status": "Pending"},
			fields=["name", "employee", "employee_name", "leave_type", "from_date", "to_date", "days"],
			order_by="creation desc", limit_page_length=6,
		)
	return {
		"tiles": [t for t in tiles if t],
		"attendance": {k: v for k, v in (attendance or {}).items()} if attendance is not None else None,
		"pending_leave": recent,
		"today": str(today),
	}
