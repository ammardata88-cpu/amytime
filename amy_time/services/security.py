"""Password / token helpers (pure Python)."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets

_ITERATIONS = 240_000
_SCHEME = "pbkdf2_sha256"
MIN_PASSWORD_LENGTH = 8


def hash_password(password: str) -> str:
	salt = os.urandom(16)
	digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
	return f"{_SCHEME}${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
	if not stored or not password:
		return False
	try:
		scheme, iterations, salt_hex, digest_hex = stored.split("$")
		if scheme != _SCHEME:
			return False
		digest = hashlib.pbkdf2_hmac(
			"sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
		)
		return hmac.compare_digest(digest.hex(), digest_hex)
	except (ValueError, TypeError):
		return False


def password_problem(password: str | None) -> str | None:
	"""Return an error code if the password is unacceptable, else None."""
	if not password or len(password) < MIN_PASSWORD_LENGTH:
		return "password_too_short"
	if password.isdigit() or password.isalpha():
		return "password_too_simple"
	return None


def new_token() -> str:
	return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
	return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_activation_code() -> str:
	return f"{secrets.randbelow(10**6):06d}"
