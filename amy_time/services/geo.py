"""Geo helpers. Pure Python (no Frappe imports) so they can be unit tested anywhere."""

from __future__ import annotations

import math
from dataclasses import dataclass

EARTH_RADIUS_M = 6_371_008.8


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
	"""Great-circle distance in metres between two WGS84 points."""
	p1, p2 = math.radians(lat1), math.radians(lat2)
	dphi = p2 - p1
	dlmb = math.radians(lng2 - lng1)
	a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
	return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def valid_coordinates(lat, lng) -> bool:
	try:
		lat, lng = float(lat), float(lng)
	except (TypeError, ValueError):
		return False
	if not (math.isfinite(lat) and math.isfinite(lng)):
		return False
	if lat == 0 and lng == 0:  # "null island" is almost always a failed GPS fix
		return False
	return -90 <= lat <= 90 and -180 <= lng <= 180


@dataclass(frozen=True)
class Place:
	name: str
	latitude: float
	longitude: float
	radius_m: float


@dataclass(frozen=True)
class NearestResult:
	place: Place | None
	distance_m: float | None
	inside: bool


def nearest_place(lat: float, lng: float, places: list[Place]) -> NearestResult:
	"""Pick the place to attribute a punch to.

	Preference: among the places whose radius contains the point, the one the point is
	deepest inside (smallest distance/radius); otherwise simply the closest place.
	"""
	if not places:
		return NearestResult(None, None, False)

	scored = []
	for p in places:
		d = haversine_m(lat, lng, p.latitude, p.longitude)
		scored.append((p, d))

	inside = [(p, d) for p, d in scored if d <= p.radius_m]
	if inside:
		p, d = min(inside, key=lambda x: x[1] / max(x[0].radius_m, 1))
		return NearestResult(p, round(d, 1), True)

	p, d = min(scored, key=lambda x: x[1])
	return NearestResult(p, round(d, 1), False)
