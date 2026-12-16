"""HTTP API used by the employee portal (/amy-time) plus a few HR-facing helpers.

Employees are not Frappe Users. The portal authenticates with an opaque device token sent in the
``X-Amy-Token`` header. Every endpoint returns ``{"ok": true, ...}`` or
``{"ok": false, "error": "<code>", ...}`` with a matching HTTP status; the portal translates codes.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, cint, date_diff, get_first_day, getdate, nowdate

from amy_time.services import auth, daily, files, hr_leave, punching, registration
from amy_time.services.auth import ApiError
from amy_time.utils import require_roles

MAX_RECORD_DAYS = 62
BACKDATE_DAYS = 31


# ---------------------------------------------------------------------------
# plumbing
# ---------------------------------------------------------------------------
def _guard(fn):
	"""Run `fn`; turn ApiError into a JSON error with the right HTTP status."""
	try:
		return fn()
	except ApiError as e:
		frappe.local.response["http_status_code"] = e.status
		return {"ok": False, "error": e.code, **e.extra}


def _session() -> dict:
	return auth.authenticate(frappe.get_request_header("X-Amy-Token"))


def _within(day, back: int = BACKDATE_DAYS, ahead: int = 0, field: str = "date") -> None:
	today = getdate(nowdate())
	d = getdate(day)
	if d < add_days(today, -back) or d > add_days(today, ahead):
		raise ApiError("date_out_of_range", field=field)


def _clean(text, limit: int = 500) -> str:
	return frappe.utils.strip_html_tags((text or "").strip())[:limit]


# ---------------------------------------------------------------------------
# public endpoints
# ---------------------------------------------------------------------------
@frappe.whitelist(allow_guest=True)
def portal_config(**_ignored):
	return {"ok": True, **auth.public_settings()}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60)
def activate(username=None, code=None, password=None, device_id=None, platform=None, user_agent=None,
			 descriptor=None, photo=None, **_ignored):
	return _guard(lambda: auth.activate(username, code, password, device_id, platform, user_agent, descriptor, photo))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=60, seconds=60)
def login(username=None, password=None, device_id=None, platform=None, user_agent=None, **_ignored):
	return _guard(lambda: auth.login(username, password, device_id, platform, user_agent))


# ---------------------------------------------------------------------------
# authenticated employee endpoints
# ---------------------------------------------------------------------------
@frappe.whitelist(allow_guest=True, methods=["POST"])
def me(**_ignored):
	def run():
		sess = _session()
		emp = frappe.db.get_value(
			"Amy Employee",
			sess["employee"],
			["name", "full_name", "username", "employee_no", "department", "designation", "face_status"],
			as_dict=True,
		)
		now = frappe.utils.now_datetime()
		day = daily.attendance_date_for(emp.name, now)
		cfg = daily.get_day_config(emp.name, day)
		record = frappe.db.get_value(
			"Amy Daily Record",
			{"employee": emp.name, "date": day},
			["status", "first_in", "last_out", "worked_hours", "late_minutes", "early_leave_minutes"],
			as_dict=True,
		)
		punches = frappe.get_all(
			"Amy Punch",
			filters={"employee": emp.name, "attendance_date": day, "status": ["!=", "Rejected"]},
			fields=["log_type", "punch_time", "status"],
			order_by="punch_time desc",
			limit=10,
		)
		return {
			"ok": True,
			"employee": emp,
			"settings": auth.public_settings(),
			"server_time": str(now),
			"today": {
				"attendance_date": str(day),
				"next_log_type": punching.next_log_type(emp.name),
				"shift": {
					"is_off": cfg["is_off"],
					"start": str(cfg["start"]) if cfg["start"] else None,
					"end": str(cfg["end"]) if cfg["end"] else None,
				},
				"record": record,
				"punches": punches,
			},
		}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def punch(log_type=None, latitude=None, longitude=None, accuracy=None, photo=None, descriptor=None, note=None,
		  **_ignored):
	def run():
		sess = _session()
		result = punching.process_punch(
			sess["employee"],
			device_id=sess["device_id"],
			log_type=log_type,
			latitude=latitude,
			longitude=longitude,
			accuracy=accuracy,
			photo=photo,
			descriptor=descriptor,
			note=note,
		)
		if not result.get("ok"):
			result["error"] = result.pop("code", "rejected")
		return result

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def my_records(from_date=None, to_date=None, **_ignored):
	def run():
		sess = _session()
		start = getdate(from_date) if from_date else get_first_day(nowdate())
		end = getdate(to_date) if to_date else getdate(nowdate())
		if end < start:
			raise ApiError("bad_range")
		if date_diff(end, start) + 1 > MAX_RECORD_DAYS:
			raise ApiError("range_too_large", max_days=MAX_RECORD_DAYS)
		rows = frappe.get_all(
			"Amy Daily Record",
			filters={"employee": sess["employee"], "date": ["between", [start, end]]},
			fields=["date", "weekday", "status", "first_in", "last_out", "worked_hours", "late_minutes",
					"early_leave_minutes", "permission_minutes", "overtime_minutes", "shift_start", "shift_end"],
			order_by="date desc",
		)
		summary: dict = {}
		for r in rows:
			summary[r.status or "None"] = summary.get(r.status or "None", 0) + 1
		return {
			"ok": True,
			"from": str(start),
			"to": str(end),
			"records": rows,
			"summary": {
				"by_status": summary,
				"worked_hours": round(sum(r.worked_hours or 0 for r in rows), 2),
				"late_minutes": sum(cint(r.late_minutes) for r in rows),
				"early_leave_minutes": sum(cint(r.early_leave_minutes) for r in rows),
				"overtime_minutes": sum(cint(r.overtime_minutes) for r in rows),
			},
		}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def my_punches(date=None, **_ignored):
	def run():
		sess = _session()
		day = getdate(date) if date else getdate(nowdate())
		rows = frappe.get_all(
			"Amy Punch",
			filters={"employee": sess["employee"], "attendance_date": day},
			fields=["name", "log_type", "punch_time", "status", "source", "location", "distance_m", "note"],
			order_by="punch_time asc",
		)
		return {"ok": True, "date": str(day), "punches": rows}

	return _guard(run)


# -- requests ----------------------------------------------------------------
REQUEST_DOCTYPES = {
	"leave": "Amy Leave Request",
	"permission": "Amy Leave Permission",
	"overtime": "Amy Overtime Request",
	"checkout": "Amy Checkout Request",
	"attendance": "Amy Attendance Request",
	"justification": "Amy Justification",
}
_SUMMARY_FIELDS = {
	"leave": ["leave_type", "from_date", "to_date", "days", "reason", "rejection_reason"],
	"permission": ["permission_type", "date", "from_time", "to_time", "minutes", "reason"],
	"overtime": ["date", "minutes", "reason"],
	"checkout": ["date", "time", "reason"],
	"attendance": ["date", "time", "reason"],
	"justification": ["date", "justification_type", "reason"],
}


def _select_options(doctype: str, fieldname: str) -> list[str]:
	return [o for o in (frappe.get_meta(doctype).get_field(fieldname).options or "").split("\n") if o]


def _build_request(kind: str, emp: str, f: dict) -> dict:
	doctype = REQUEST_DOCTYPES[kind]
	reason = _clean(f.get("reason"))
	base = {"doctype": doctype, "employee": emp, "status": "Pending"}

	def need(*names):
		for n in names:
			if not f.get(n):
				raise ApiError("missing_field", field=n)

	if kind == "leave":
		need("leave_type", "from_date", "to_date")
		if not frappe.db.exists("Amy Leave Type", {"name": f["leave_type"], "is_active": 1, "show_in_portal": 1}):
			raise ApiError("bad_value", field="leave_type")
		_within(f["from_date"], BACKDATE_DAYS, 365, "from_date")
		_within(f["to_date"], BACKDATE_DAYS, 365, "to_date")
		return {**base, "leave_type": f["leave_type"], "from_date": getdate(f["from_date"]),
				"to_date": getdate(f["to_date"]), "reason": reason}
	if kind == "permission":
		need("date", "from_time", "to_time")
		ptype = f.get("permission_type") or "Personal"
		if ptype not in _select_options(doctype, "permission_type"):
			raise ApiError("bad_value", field="permission_type")
		_within(f["date"], BACKDATE_DAYS, BACKDATE_DAYS)
		return {**base, "permission_type": ptype, "date": getdate(f["date"]), "from_time": f["from_time"],
				"to_time": f["to_time"], "reason": reason}
	if kind == "overtime":
		need("date", "minutes")
		_within(f["date"], BACKDATE_DAYS, BACKDATE_DAYS)
		return {**base, "date": getdate(f["date"]), "minutes": cint(f["minutes"]), "reason": reason}
	if kind in ("checkout", "attendance"):
		need("date", "time", "reason")
		_within(f["date"], BACKDATE_DAYS, 0)
		return {**base, "date": getdate(f["date"]), "time": f["time"], "reason": reason}
	# justification
	need("date", "reason")
	jtype = f.get("justification_type") or "Late"
	if jtype not in _select_options(doctype, "justification_type"):
		raise ApiError("bad_value", field="justification_type")
	_within(f["date"], BACKDATE_DAYS, 0)
	return {**base, "date": getdate(f["date"]), "justification_type": jtype, "reason": reason}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def submit_request(request_type=None, leave_type=None, permission_type=None, justification_type=None,
				   date=None, from_date=None, to_date=None, time=None, from_time=None, to_time=None,
				   minutes=None, reason=None, attachment=None, **_ignored):
	def run():
		sess = _session()
		if request_type not in REQUEST_DOCTYPES:
			raise ApiError("bad_request_type")
		fields = {
			"leave_type": leave_type, "permission_type": permission_type,
			"justification_type": justification_type, "date": date, "from_date": from_date,
			"to_date": to_date, "time": time, "from_time": from_time, "to_time": to_time,
			"minutes": minutes, "reason": reason,
		}
		values = _build_request(request_type, sess["employee"], fields)
		stored = None
		if attachment and request_type == "leave":
			try:
				content, ext = files.decode_image(attachment)
			except files.InvalidImage as exc:
				raise ApiError("bad_photo") from exc
			stored = files.store_private_file(content, ext, "leave")
			values["attachment"] = stored[1]
		savepoint = "amy_request"
		frappe.db.savepoint(savepoint)
		try:
			doc = frappe.get_doc(values)
			doc.flags.ignore_permissions = True
			doc.insert()
		except frappe.ValidationError as exc:
			frappe.db.rollback(save_point=savepoint)
			frappe.clear_messages()
			raise ApiError("validation", message=frappe.utils.strip_html_tags(str(exc))) from exc
		if stored:
			files.attach_file(stored[0], doc.doctype, doc.name, "attachment")
		return {"ok": True, "name": doc.name, "status": doc.status}

	return _guard(run)


# -- leave & pay ----------------------------------------------------------------
@frappe.whitelist(allow_guest=True, methods=["POST"])
def my_leave(**_ignored):
	"""Leave types the employee may request, and the balance of the balance-based ones."""
	def run():
		sess = _session()
		types = frappe.get_all(
			"Amy Leave Type",
			filters={"is_active": 1, "show_in_portal": 1},
			fields=["name", "is_balance_based", "requires_attachment", "gender"],
			order_by="is_balance_based desc, name asc",
		)
		gender = frappe.db.get_value("Amy Employee", sess["employee"], "gender")
		out = []
		for t in types:
			if t.gender in ("Male", "Female") and gender and t.gender != gender:
				continue
			row = {"name": t.name, "requires_attachment": cint(t.requires_attachment),
				   "balance_based": cint(t.is_balance_based)}
			if cint(t.is_balance_based):
				row["balance"] = round(hr_leave.balance(sess["employee"], t.name), 2)
			out.append(row)
		return {"ok": True, "types": out}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def my_payslips(**_ignored):
	def run():
		sess = _session()
		rows = frappe.get_all(
			"Amy Salary Slip",
			filters={"employee": sess["employee"], "status": ["in", ["Approved", "Paid"]]},
			fields=["name", "start_date", "end_date", "gross_pay", "total_deductions", "net_pay", "status"],
			order_by="end_date desc",
			limit=24,
		)
		return {"ok": True, "payslips": rows}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def my_payslip(name=None, **_ignored):
	def run():
		sess = _session()
		slip = frappe.db.get_value(
			"Amy Salary Slip",
			{"name": name or "", "employee": sess["employee"], "status": ["in", ["Approved", "Paid"]]},
			["name", "start_date", "end_date", "gross_pay", "total_deductions", "net_pay", "status", "absent_days",
			 "unpaid_leave_days", "late_minutes", "overtime_minutes"],
			as_dict=True,
		)
		if not slip:
			raise ApiError("not_found")
		lines = frappe.get_all(
			"Amy Salary Slip Line",
			filters={"parent": slip.name, "parenttype": "Amy Salary Slip", "statistical": 0},
			fields=["component", "type", "amount"],
			order_by="idx asc",
			parent_doctype="Amy Salary Slip",
		)
		return {"ok": True, "payslip": slip, "lines": lines}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def my_requests(**_ignored):
	def run():
		sess = _session()
		out = []
		for kind, doctype in REQUEST_DOCTYPES.items():
			rows = frappe.get_all(
				doctype,
				filters={"employee": sess["employee"]},
				fields=["name", "status", "creation", *_SUMMARY_FIELDS[kind]],
				order_by="creation desc",
				limit=20,
			)
			for r in rows:
				out.append({"type": kind, **r})
		out.sort(key=lambda r: r["creation"], reverse=True)
		return {"ok": True, "requests": out[:40]}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def cancel_request(request_type=None, name=None, **_ignored):
	def run():
		sess = _session()
		if request_type not in REQUEST_DOCTYPES or not name:
			raise ApiError("bad_request_type")
		doctype = REQUEST_DOCTYPES[request_type]
		row = frappe.db.get_value(doctype, name, ["employee", "status"], as_dict=True)
		if not row or row.employee != sess["employee"]:
			raise ApiError("not_found", 404)
		if row.status != "Pending":
			raise ApiError("not_pending")
		if request_type == "leave":
			frappe.db.set_value(doctype, name, "status", "Cancelled")
		else:
			frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)
		return {"ok": True}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def notifications(**_ignored):
	def run():
		sess = _session()
		dept = frappe.db.get_value("Amy Employee", sess["employee"], "department")
		rows = frappe.db.sql(
			"""
			select name, title, message, posted_on
			from `tabAmy Notification`
			where is_active = 1
			  and (target = 'All'
				   or (target = 'Employee' and employee = %(emp)s)
				   or (target = 'Department' and department = %(dept)s))
			order by posted_on desc
			limit 30
			""",
			{"emp": sess["employee"], "dept": dept},
			as_dict=True,
		)
		return {"ok": True, "notifications": rows}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def update_face(descriptor=None, photo=None, **_ignored):
	def run():
		sess = _session()
		desc = auth._parse_descriptor(descriptor)
		image = auth._parse_photo(photo)
		if image is None:
			raise ApiError("bad_photo")
		request = registration.create_request(
			sess["employee"], registration.FACE_UPDATE, descriptor=desc, photo=image, device_id=sess["device_id"]
		)
		return {"ok": True, "status": request.status, "duplicate": bool(request.duplicate_of)}

	return _guard(run)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def logout(**_ignored):
	def run():
		sess = _session()
		auth.logout(sess["device"])
		return {"ok": True}

	return _guard(run)


# ---------------------------------------------------------------------------
# HR-facing helpers (regular Frappe session)
# ---------------------------------------------------------------------------
@frappe.whitelist(methods=["POST"])
def rebuild_daily(employee: str | None = None, from_date: str | None = None, to_date: str | None = None):
	"""Recalculate daily records. Without `employee`, every active employee (runs in the background)."""
	require_roles()
	end = getdate(to_date) if to_date else getdate(nowdate())
	start = getdate(from_date) if from_date else add_days(end, -6)
	if end < start:
		frappe.throw(_("To Date cannot be before From Date."))
	if date_diff(end, start) > 366:
		frappe.throw(_("Choose a range of at most one year."))
	if employee:
		daily.rebuild_range_async(employee, start, end)
	else:
		frappe.enqueue(
			"amy_time.tasks.rebuild_all",
			queue="long",
			timeout=3600,
			from_date=str(start),
			to_date=str(end),
		)
	return {"ok": True, "from": str(start), "to": str(end), "queued": not employee}


@frappe.whitelist()
def punch_window_preview(employee: str, when: str):
	"""Tell HR which attendance day a punch at `when` would be attributed to (handy for night shifts)."""
	require_roles()
	return str(daily.attendance_date_for(employee, when))

