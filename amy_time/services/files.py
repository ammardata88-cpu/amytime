"""Image upload helpers: validate base64 images from the browser and store them privately."""

from __future__ import annotations

import base64
import binascii

import frappe

_MAGIC = ((b"\xff\xd8\xff", "jpg"), (b"\x89PNG\r\n\x1a\n", "png"))


class InvalidImage(ValueError):
	pass


def decode_image(data: str | None, max_kb: int = 1500) -> tuple[bytes, str]:
	"""Decode a base64 / data-URL image. Only real JPEG or PNG bytes are accepted."""
	if not data or not isinstance(data, str):
		raise InvalidImage("empty")
	if data.startswith("data:"):
		try:
			data = data.split(",", 1)[1]
		except IndexError as exc:
			raise InvalidImage("bad data url") from exc
	# base64 inflates by 4/3; reject early so we never decode giant payloads
	if len(data) > int(max_kb * 1024 * 4 / 3) + 16:
		raise InvalidImage("too large")
	try:
		raw = base64.b64decode(data, validate=True)
	except (binascii.Error, ValueError) as exc:
		raise InvalidImage("bad base64") from exc
	if len(raw) > max_kb * 1024:
		raise InvalidImage("too large")
	for magic, ext in _MAGIC:
		if raw.startswith(magic):
			return raw, ext
	raise InvalidImage("unsupported type")


def save_private_image(content: bytes, ext: str, doctype: str, name: str, fieldname: str, prefix: str) -> str:
	"""Attach `content` to the document as a private File and write its URL to `fieldname`."""
	file_doc = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{prefix}-{frappe.generate_hash(length=10)}.{ext}",
			"attached_to_doctype": doctype,
			"attached_to_name": name,
			"attached_to_field": fieldname,
			"is_private": 1,
			"content": content,
		}
	)
	file_doc.flags.ignore_permissions = True
	file_doc.insert()
	frappe.db.set_value(doctype, name, fieldname, file_doc.file_url, update_modified=False)
	return file_doc.file_url


def store_private_file(content: bytes, ext: str, prefix: str) -> tuple[str, str]:
	"""Create a private File that is not attached yet; returns (file name, url). Attach it with
	`attach_file` once the document exists, so HR can open it."""
	file_doc = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{prefix}-{frappe.generate_hash(length=10)}.{ext}",
			"is_private": 1,
			"content": content,
		}
	)
	file_doc.flags.ignore_permissions = True
	file_doc.insert()
	return file_doc.name, file_doc.file_url


def attach_file(file_name: str, doctype: str, name: str, fieldname: str) -> None:
	frappe.db.set_value(
		"File", file_name,
		{"attached_to_doctype": doctype, "attached_to_name": name, "attached_to_field": fieldname},
		update_modified=False,
	)
