"""Employee authentication for the portal (employees are not Frappe Users).

Flow: HR creates an Amy Employee -> employee activates with username + activation code
(sets a password, captures a face, binds the phone) -> HR approves (or auto-approve) ->
employee logs in and receives an opaque token tied to that device.
The token is stored only as a SHA-256 digest on the Amy Device row.
"""

from __future__ import annotations

import hmac
import re
from datetime import timedelta

import frappe
from frappe.utils import add_to_date, cint, get_datetime, now_datetime

from amy_time.services import face, registration, security
from amy_time.services.files import InvalidImage, decode_image
from amy_time.utils import get_settings

DEVICE_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{8,140}$")
_EMP_FIELDS = [
	"name", "full_name", "username", "employee_no", "department", "designation", "status",
	"face_status", "password_hash", "failed_attempts", "locked_until", "activation_code",
	"allow_app", "shift_plan", "location_group",
]


class ApiError(Exception):
	def __init__(self, code: str, status: int = 400, **extra):
		super().__init__(code)
		self.code, self.status, self.extra = code, status, extra


def _employee_by_username(username: str | None):
	username = (username or "").strip().lower()
	if not username or len(username) > 140:
		return None
	return frappe.db.get_value("Amy Employee", {"username": username}, _EMP_FIELDS, as_dict=True)


def _register_failure(emp) -> None:
	s = get_settings()
	attempts = cint(emp.failed_attempts) + 1
	values = {"failed_attempts": attempts, "last_failed": now_datetime()}
	if attempts >= (cint(s.max_failed_attempts) or 5):
		values["locked_until"] = add_to_date(now_datetime(), minutes=cint(s.lockout_minutes) or 15)
		values["failed_attempts"] = 0
	frappe.db.set_value("Amy Employee", emp.name, values, update_modified=False)


def _check_locked(emp) -> None:
	if emp.locked_until and get_datetime(emp.locked_until) > now_datetime():
		minutes = int((get_datetime(emp.locked_until) - now_datetime()).total_seconds() // 60) + 1
		raise ApiError("locked", 423, minutes=minutes)


def _valid_device_id(device_id: str | None) -> str:
	device_id = (device_id or "").strip()
	if not DEVICE_ID_RE.match(device_id):
		raise ApiError("bad_device")
	return device_id


def _parse_photo(photo) -> tuple[bytes, str] | None:
	if not photo:
		return None
	try:
		return decode_image(photo)
	except InvalidImage as exc:
		raise ApiError("bad_photo") from exc


def _parse_descriptor(raw) -> list[float]:
	try:
		return face.parse_descriptor(raw)
	except face.InvalidDescriptor as exc:
		raise ApiError("bad_face") from exc


def face_required() -> bool:
	s = get_settings()
	return bool(cint(s.require_face) and (s.punch_method or "face") != "device")


# ---------------------------------------------------------------------------
# activation
# ---------------------------------------------------------------------------
def activate(username, code, password, device_id, platform, user_agent, descriptor, photo) -> dict:
	emp = _employee_by_username(username)
	if not emp:
		raise ApiError("invalid_activation", 400)
	_check_locked(emp)
	if emp.status != "Pending Activation":
		raise ApiError("invalid_activation", 400)
	if not emp.activation_code or not hmac.compare_digest(str(code or "").strip(), emp.activation_code):
		_register_failure(emp)
		frappe.db.commit()  # keep the failure counter even though we return an error
		raise ApiError("invalid_activation", 400)

	problem = security.password_problem(password)
	if problem:
		raise ApiError(problem)
	device_id = _valid_device_id(device_id)

	desc = image = None
	if face_required():
		desc = _parse_descriptor(descriptor)
		image = _parse_photo(photo)
		if image is None:
			raise ApiError("bad_photo")
	elif descriptor:
		desc = _parse_descriptor(descriptor)
		image = _parse_photo(photo)

	request = registration.create_request(
		emp.name,
		registration.ACTIVATION,
		descriptor=desc,
		photo=image,
		device_id=device_id,
		user_agent=f"{platform or ''} | {user_agent or ''}",
		password_hash=security.hash_password(password),
	)
	frappe.db.set_value("Amy Employee", emp.name, {"activation_code": "", "failed_attempts": 0}, update_modified=False)
	return {"ok": True, "status": request.status, "duplicate": bool(request.duplicate_of)}


# ---------------------------------------------------------------------------
# login / session
# ---------------------------------------------------------------------------
def login(username, password, device_id, platform, user_agent) -> dict:
	device_id = _valid_device_id(device_id)
	emp = _employee_by_username(username)
	if not emp:
		security.verify_password(password or "", security.hash_password("timing-equaliser"))
		raise ApiError("invalid_credentials", 401)
	_check_locked(emp)

	if not security.verify_password(password or "", emp.password_hash):
		_register_failure(emp)
		frappe.db.commit()  # persist the counter; we are about to return an error
		raise ApiError("invalid_credentials", 401)

	if emp.status == "Pending Activation":
		raise ApiError("pending_approval", 403)
	if emp.status != "Active" or not cint(emp.allow_app):
		raise ApiError("inactive", 403)

	device_name = _resolve_device(emp, device_id, platform, user_agent)

	token = security.new_token()
	ttl = cint(get_settings().token_ttl_days) or 30
	now = now_datetime()
	frappe.db.set_value(
		"Amy Device",
		device_name,
		{
			"token": security.token_digest(token),
			"token_expires": now + timedelta(days=ttl),
			"last_seen": now,
			"platform": (platform or "")[:140],
			"user_agent": (user_agent or "")[:500],
		},
		update_modified=False,
	)
	frappe.db.set_value("Amy Employee", emp.name, {"failed_attempts": 0, "locked_until": None, "last_login": now},
						update_modified=False)
	return {"ok": True, "token": token}


def _resolve_device(emp, device_id: str, platform, user_agent) -> str:
	s = get_settings()
	device = frappe.db.get_value("Amy Device", {"employee": emp.name, "device_id": device_id}, ["name", "status"], as_dict=True)
	if device:
		if device.status == "Blocked":
			raise ApiError("device_blocked", 403)
		if device.status == "Pending":
			raise ApiError("device_pending", 403)
		return device.name

	has_active = frappe.db.exists("Amy Device", {"employee": emp.name, "status": "Active"})
	now = now_datetime()
	base = {
		"doctype": "Amy Device",
		"employee": emp.name,
		"device_id": device_id,
		"platform": (platform or "")[:140],
		"user_agent": (user_agent or "")[:500],
		"first_seen": now,
		"last_seen": now,
	}

	if not cint(s.device_binding) or not has_active:
		doc = frappe.get_doc({**base, "status": "Active"})
		doc.flags.ignore_permissions = True
		doc.insert()
		return doc.name

	# employee is bound to another phone: park this one and ask for approval
	doc = frappe.get_doc({**base, "status": "Pending"})
	doc.flags.ignore_permissions = True
	doc.insert()
	request = registration.create_request(
		emp.name, registration.DEVICE_CHANGE, device_id=device_id, user_agent=f"{platform or ''} | {user_agent or ''}"
	)
	if request.status == "Approved":
		return doc.name  # auto-approved: the device row is now Active
	raise ApiError("device_pending", 403)


def authenticate(token: str | None) -> dict:
	"""Resolve a bearer token to {'employee': name, 'device': device_row_name, 'device_id': ...}."""
	if not token or len(token) > 200:
		raise ApiError("invalid_token", 401)
	row = frappe.db.get_value(
		"Amy Device",
		{"token": security.token_digest(token)},
		["name", "employee", "status", "device_id", "token_expires", "last_seen"],
		as_dict=True,
	)
	if not row or row.status != "Active":
		raise ApiError("invalid_token", 401)
	now = now_datetime()
	if not row.token_expires or get_datetime(row.token_expires) < now:
		raise ApiError("session_expired", 401)
	status, allow = frappe.db.get_value("Amy Employee", row.employee, ["status", "allow_app"])
	if status != "Active" or not cint(allow):
		raise ApiError("inactive", 403)

	if not row.last_seen or (now - get_datetime(row.last_seen)).total_seconds() > 300:
		ttl = cint(get_settings().token_ttl_days) or 30
		frappe.db.set_value(
			"Amy Device", row.name, {"last_seen": now, "token_expires": now + timedelta(days=ttl)}, update_modified=False
		)
	return {"employee": row.employee, "device": row.name, "device_id": row.device_id}


def logout(device_name: str) -> None:
	frappe.db.set_value("Amy Device", device_name, {"token": None, "token_expires": None}, update_modified=False)


def public_settings() -> dict:
	s = get_settings()
	return {
		"portal_title": s.portal_title or "Amy Time",
		"face_required": face_required(),
		"face_threshold": float(s.face_threshold or 0.5),
		"require_location": bool(cint(s.require_location)),
		"max_gps_accuracy_m": cint(s.max_gps_accuracy_m),
		"allow_pending_outside": bool(cint(s.allow_pending_outside)),
	}
