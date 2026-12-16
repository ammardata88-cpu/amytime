"""Small money helpers (pure Python)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def r2(value: float | int | str | None) -> float:
	"""Round half-up to 2 decimals (banker's rounding would surprise accountants)."""
	if value in (None, ""):
		return 0.0
	return float(Decimal(repr(round(float(value), 6))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
