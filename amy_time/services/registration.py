"""Registration requests: employee activation, face update and device change."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime

from amy_time.services import face
from amy_time.services.files import save_private_image
from amy_time.utils import get_settings, notify_employee

ACTIVATION = "Activation"
FACE_UPDATE = "Face Update"
DEVICE_CHANGE = "Device Change"


def find_duplicate_face(employee: str, descriptor: list[float]):
	"""Return (other_employee, distance) if the face matches another enrolled employee."""
	threshold = flt(get_settings().face_threshold) or 0.5
	gallery = []
	for row in frappe.get_all(
		"Amy Employee",
		filters={"face_status": "Enrolled", "name": ["!=", employee]},
		fields=["name", "face_descriptor"],
	):
		try:
			gallery.append((row.name, face.parse_descriptor(row.face_descriptor)))
		except face.InvalidDescriptor:
			continue
	name, dist = face.closest(descriptor, gallery)
	if name is not None and dist <= threshold:
		return name, dist
	return None, None


def create_request(
	employee: str,
	request_type: str,
	*,
	descriptor: list[float] | None = None,
	photo: tuple[bytes, str] | None = None,
	device_id: str | None = None,
	user_agent: str | None = None,
	password_hash: str | None = None,
):
	"""Create a registration request; auto-approves when allowed and no duplicate face is found."""
	settings = get_settings()

	# A newer request replaces older open ones of the same type.
	for old in frappe.get_all(
		"Amy Registration Request",
		filters={"employee": employee, "request_type": request_type, "status": "Pending"},
		pluck="name",
	):
		frappe.db.set_value(
			"Amy Registration Request",
			old,
			{"status": "Rejected", "rejection_reason": _("Superseded by a newer request")},
			update_modified=False,
		)

	dup_name = dup_dist = None
	if descriptor and cint(settings.check_duplicate_face):
		dup_name, dup_dist = find_duplicate_face(employee, descriptor)

	doc = frappe.get_doc(
		{
			"doctype": "Amy Registration Request",
			"employee": employee,
			"request_type": request_type,
			"status": "Pending",
			"device_id": device_id,
			"user_agent": (user_agent or "")[:500],
			"face_descriptor": face.serialize(descriptor) if descriptor else None,
			"password_hash": password_hash,
			"duplicate_of": dup_name,
			"duplicate_distance": dup_dist,
		}
	)
	doc.flags.ignore_permissions = True
	doc.insert()
	if photo:
		save_private_image(photo[0], photo[1], doc.doctype, doc.name, "face_photo", "face")
		doc.reload()

	if cint(settings.auto_approve_registration) and not dup_name:
		approve(doc, system=True)
	return doc


def _apply_face(emp, request) -> None:
	if request.face_descriptor:
		emp.face_descriptor = request.face_descriptor
		emp.face_status = "Enrolled"
	if request.face_photo:
		emp.face_photo = request.face_photo


def _activate_device(emp, request, replace: bool) -> None:
	if not request.device_id:
		return
	if replace:
		for other in frappe.get_all(
			"Amy Device",
			filters={"employee": emp.name, "status": "Active", "device_id": ["!=", request.device_id]},
			pluck="name",
		):
			frappe.db.set_value("Amy Device", other, {"status": "Blocked", "token": None}, update_modified=False)

	existing = frappe.db.get_value("Amy Device", {"employee": emp.name, "device_id": request.device_id})
	if existing:
		frappe.db.set_value("Amy Device", existing, "status", "Active")
		return
	device = frappe.get_doc(
		{
			"doctype": "Amy Device",
			"employee": emp.name,
			"device_id": request.device_id,
			"status": "Active",
			"user_agent": request.user_agent,
			"first_seen": now_datetime(),
			"last_seen": now_datetime(),
		}
	)
	device.flags.ignore_permissions = True
	device.insert()


def approve(request, ignore_duplicate: bool = False, system: bool = False) -> None:
	if request.status != "Pending":
		frappe.throw(_("This request has already been reviewed."))
	if request.duplicate_of and not ignore_duplicate:
		frappe.throw(
			_("The face matches employee {0}. Review the photos; approve only if this is not a duplicate account.").format(
				request.duplicate_of
			)
		)

	emp = frappe.get_doc("Amy Employee", request.employee)
	if request.request_type == ACTIVATION:
		if request.password_hash:
			emp.password_hash = request.password_hash
		emp.status = "Active"
		emp.activation_code = ""
		_apply_face(emp, request)
		_activate_device(emp, request, replace=False)
	elif request.request_type == FACE_UPDATE:
		_apply_face(emp, request)
	elif request.request_type == DEVICE_CHANGE:
		_activate_device(emp, request, replace=True)
	emp.flags.ignore_permissions = True
	emp.save()

	_finish(request, "Approved", system=system)
	notify_employee(emp.name, _("Request approved"), _("Your {0} request was approved.").format(_(request.request_type)))


def reject(request, reason: str | None = None) -> None:
	if request.status != "Pending":
		frappe.throw(_("This request has already been reviewed."))
	if request.request_type == DEVICE_CHANGE and request.device_id:
		device = frappe.db.get_value("Amy Device", {"employee": request.employee, "device_id": request.device_id})
		if device:
			frappe.db.set_value("Amy Device", device, {"status": "Blocked", "token": None}, update_modified=False)
	request.rejection_reason = reason or request.rejection_reason
	_finish(request, "Rejected")
	notify_employee(
		request.employee,
		_("Request rejected"),
		_("Your {0} request was rejected. {1}").format(_(request.request_type), reason or ""),
	)


def _finish(request, status: str, system: bool = False) -> None:
	request.status = status
	request.approved_by = None if system else frappe.session.user
	request.approved_on = now_datetime()
	request.flags.ignore_permissions = True
	request.save()
