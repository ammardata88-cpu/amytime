"""The punch engine: verifies an employee's check-in / check-out and records the outcome.

Every attempt ends in one of three states:
  * Approved  - an "Amy Punch" is created and counts towards attendance.
  * Pending   - an outside-location punch sent with a reason; waits for HR.
  * Rejected  - an "Amy Rejected Punch" is logged with the evidence so HR can review it.
"""

from __future__ import annotations

import frappe
from frappe.utils import cint, flt, get_datetime, now_datetime

from amy_time.services import face, geo
from amy_time.services.daily import attendance_date_for
from amy_time.services.files import InvalidImage, decode_image, save_private_image
from amy_time.utils import get_settings


def _load_places(group_name: str | None) -> list[geo.Place]:
	if not group_name or not frappe.db.exists("Amy Location Group", group_name):
		return []
	group = frappe.get_cached_doc("Amy Location Group", group_name)
	names = [row.location for row in group.locations]
	if not names:
		return []
	rows = frappe.get_all(
		"Amy Location",
		filters={"name": ["in", names], "is_active": 1},
		fields=["name", "latitude", "longitude", "radius_m"],
	)
	return [geo.Place(r.name, flt(r.latitude), flt(r.longitude), flt(r.radius_m)) for r in rows]


def next_log_type(employee: str) -> str:
	"""Suggest the next punch type from today's attendance-day history."""
	day = attendance_date_for(employee, now_datetime())
	last = frappe.db.get_value(
		"Amy Punch",
		{"employee": employee, "attendance_date": day, "status": ["!=", "Rejected"]},
		"log_type",
		order_by="punch_time desc",
	)
	return "OUT" if last == "IN" else "IN"


def process_punch(
	employee: str,
	*,
	device_id: str | None,
	log_type: str,
	latitude=None,
	longitude=None,
	accuracy=None,
	photo: str | None = None,
	descriptor=None,
	note: str | None = None,
) -> dict:
	settings = get_settings()
	emp = frappe.get_doc("Amy Employee", employee)
	now = now_datetime()
	log_type = (log_type or "").upper()
	note = (note or "").strip()[:500] or None

	if log_type not in ("IN", "OUT"):
		return {"ok": False, "code": "bad_log_type"}

	image: tuple[bytes, str] | None = None
	if photo:
		try:
			image = decode_image(photo)
		except InvalidImage:
			image = None

	evidence: dict = {
		"latitude": None,
		"longitude": None,
		"accuracy_m": None,
		"location": None,
		"distance_m": None,
		"face_distance": None,
	}

	def reject(reason: str, details: str = "", **extra) -> dict:
		doc = frappe.get_doc(
			{
				"doctype": "Amy Rejected Punch",
				"employee": emp.name,
				"log_type": log_type,
				"punch_time": now,
				"reason": reason,
				"details": details[:500],
				"device_id": device_id,
				**evidence,
			}
		)
		doc.flags.ignore_permissions = True
		doc.insert()
		if image and cint(settings.save_punch_photo):
			save_private_image(image[0], image[1], doc.doctype, doc.name, "photo", "rejected")
		return {"ok": False, "code": reason, "details": details, **extra}

	# 1. may this employee punch from the app at all?
	if emp.status != "Active" or not cint(emp.allow_app):
		return reject("Not Allowed", "Employee inactive or app punching disabled")

	# 2. rate limit between two punches
	gap = cint(settings.min_minutes_between_punches)
	if gap > 0:
		last = frappe.db.get_value(
			"Amy Punch",
			{"employee": emp.name, "status": ["in", ["Approved", "Pending"]]},
			"punch_time",
			order_by="punch_time desc",
		)
		if last and (now - get_datetime(last)).total_seconds() < gap * 60:
			return reject("Too Soon", f"Less than {gap} minute(s) since the previous punch")

	# 3. face
	method = settings.punch_method or "face"
	face_enabled = cint(settings.require_face) and method in ("face", "face_or_device")
	candidate = None
	if descriptor not in (None, "", []):
		try:
			candidate = face.parse_descriptor(descriptor)
		except face.InvalidDescriptor:
			candidate = None
	must_verify = bool(face_enabled and (method == "face" or candidate is not None))
	if must_verify:
		if emp.face_status != "Enrolled" or not emp.face_descriptor:
			return reject("Face Not Enrolled", "No enrolled face for this employee")
		if candidate is None:
			return reject("No Face", "No usable face descriptor was sent")
		distance = face.distance(candidate, face.parse_descriptor(emp.face_descriptor))
		evidence["face_distance"] = round(distance, 4)
		if distance > flt(settings.face_threshold or 0.5):
			return reject("Face Mismatch", f"distance {distance:.3f} > {flt(settings.face_threshold or 0.5):.3f}")

	# 4. location
	group_name = emp.location_group or settings.default_location_group
	group = frappe.get_cached_doc("Amy Location Group", group_name) if group_name and frappe.db.exists(
		"Amy Location Group", group_name
	) else None
	anywhere = cint(emp.allow_anywhere) or bool(group and cint(group.allow_anywhere))
	need_location = bool(cint(settings.require_location) and not anywhere)
	have_coords = geo.valid_coordinates(latitude, longitude)
	inside = False
	status = "Approved"

	if have_coords:
		evidence["latitude"], evidence["longitude"] = flt(latitude), flt(longitude)
		evidence["accuracy_m"] = flt(accuracy) if accuracy not in (None, "") else None
		nearest = geo.nearest_place(flt(latitude), flt(longitude), _load_places(group_name))
		if nearest.place:
			evidence["location"], evidence["distance_m"] = nearest.place.name, nearest.distance_m
			inside = nearest.inside

	if need_location:
		if not have_coords:
			return reject("No Location", "Location was not available")
		max_accuracy = cint(settings.max_gps_accuracy_m)
		if max_accuracy and evidence["accuracy_m"] and evidence["accuracy_m"] > max_accuracy:
			return reject("Weak GPS", f"GPS accuracy {evidence['accuracy_m']:.0f} m > {max_accuracy} m")
		if not inside:
			detail = (
				f"{evidence['distance_m']:.0f} m from {evidence['location']}"
				if evidence["location"]
				else "No active location configured for this employee"
			)
			if not cint(settings.allow_pending_outside):
				return reject("Out Of Location", detail)
			if not note:
				# Nothing is logged yet: the app asks for a reason and sends the punch again.
				return {
					"ok": False,
					"code": "Out Of Location",
					"needs_reason": True,
					"details": detail,
					"distance_m": evidence["distance_m"],
				}
			status = "Pending"

	# 5. record it
	punch = frappe.get_doc(
		{
			"doctype": "Amy Punch",
			"employee": emp.name,
			"log_type": log_type,
			"punch_time": now,
			"status": status,
			"source": "App",
			"note": note,
			"device_id": device_id,
			**evidence,
		}
	)
	punch.flags.ignore_permissions = True
	punch.insert()
	if image and cint(settings.save_punch_photo):
		save_private_image(image[0], image[1], punch.doctype, punch.name, "photo", "punch")

	return {
		"ok": True,
		"status": status,
		"punch": punch.name,
		"log_type": log_type,
		"time": str(now),
		"location": evidence["location"],
		"distance_m": evidence["distance_m"],
		"inside": inside,
	}
