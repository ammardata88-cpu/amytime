"""Face descriptor helpers (pure Python).

Descriptors are the 128-dimension vectors produced in the browser by face-api.js
(FaceRecognitionNet). Matching is plain Euclidean distance; smaller = more similar.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable

DESCRIPTOR_LENGTH = 128
_MAX_ABS = 5.0  # real descriptors sit comfortably inside (-1, 1); this only rejects garbage


class InvalidDescriptor(ValueError):
	pass


def parse_descriptor(raw) -> list[float]:
	"""Accept a JSON string or a list/tuple of numbers and return a validated list of floats."""
	if raw is None or raw == "":
		raise InvalidDescriptor("empty")
	if isinstance(raw, (str, bytes)):
		try:
			raw = json.loads(raw)
		except ValueError as exc:
			raise InvalidDescriptor("not valid JSON") from exc
	if isinstance(raw, dict):  # {"0": .., "1": ..} as produced by JSON.stringify(Float32Array)
		try:
			raw = [raw[str(i)] for i in range(len(raw))]
		except KeyError as exc:
			raise InvalidDescriptor("bad object descriptor") from exc
	if not isinstance(raw, (list, tuple)) or len(raw) != DESCRIPTOR_LENGTH:
		raise InvalidDescriptor(f"descriptor must contain {DESCRIPTOR_LENGTH} numbers")
	out = []
	for v in raw:
		if isinstance(v, bool) or not isinstance(v, (int, float)):
			raise InvalidDescriptor("descriptor values must be numbers")
		v = float(v)
		if not math.isfinite(v) or abs(v) > _MAX_ABS:
			raise InvalidDescriptor("descriptor value out of range")
		out.append(v)
	return out


def distance(a: list[float], b: list[float]) -> float:
	if len(a) != len(b):
		raise InvalidDescriptor("length mismatch")
	return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)))


def closest(candidate: list[float], gallery: Iterable[tuple[str, list[float]]]):
	"""Return (name, distance) of the nearest gallery entry, or (None, inf)."""
	best_name, best = None, math.inf
	for name, desc in gallery:
		try:
			d = distance(candidate, desc)
		except InvalidDescriptor:
			continue
		if d < best:
			best_name, best = name, d
	return best_name, best


def serialize(descriptor: list[float]) -> str:
	return json.dumps([round(v, 6) for v in descriptor], separators=(",", ":"))
