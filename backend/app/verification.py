"""Mock KYC verification — deterministic, offline, demo-safe.

No real KYC provider is called. This module does two jobs:

1. ``validate_id`` — format-checks an ID number the moment it's captured, so the
   brain can re-ask immediately (the "error recovery" showcase) instead of failing
   only at the end.
2. ``run_verification`` — the final "verification" step: confirms all required
   fields are present and well-formed, then returns a pass/fail with a reference id
   on success or a spoken-friendly reason on failure.

Reference ids are deterministic (derived from the data) so the demo has no
randomness — handy for a scripted recording.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

# Indian PAN: 5 letters, 4 digits, 1 letter (e.g. ABCDE1234F).
_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
# Aadhaar: 12 digits (we ignore the Verhoeff checksum for the demo).
_AADHAAR_RE = re.compile(r"^\d{12}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PINCODE_RE = re.compile(r"^\d{6}$")
_PHONE_RE = re.compile(r"^(\+91)?[6-9]\d{9}$")

# Fields that must be filled before the final verification can run.
REQUIRED_FIELDS = (
    "fullName", "dob", "addressLine", "city", "state", "pincode",
    "email", "phone", "idType", "idNumber",
)

_FIELD_LABELS = {
    "fullName": "full name",
    "dob": "date of birth",
    "addressLine": "address",
    "city": "city",
    "state": "state",
    "pincode": "pincode",
    "email": "email",
    "phone": "phone number",
    "idType": "ID type",
    "idNumber": "ID number",
}


@dataclass(frozen=True)
class CheckResult:
    """Outcome of a single field check or the final verification."""

    ok: bool
    reason: str = ""  # spoken-friendly explanation when ok is False


def _normalize_id(id_number: str) -> str:
    return re.sub(r"\s+", "", id_number).upper()


def validate_id(id_type: str, id_number: str) -> CheckResult:
    """Format-check an ID as soon as it's captured (drives early error recovery)."""
    kind = (id_type or "").strip().upper()
    number = _normalize_id(id_number)
    if kind == "PAN":
        if _PAN_RE.match(number):
            return CheckResult(ok=True)
        return CheckResult(
            ok=False,
            reason="that PAN doesn't look right — it should be five letters, four "
            "digits, then one letter, like ABCDE1234F",
        )
    if kind == "AADHAAR":
        if _AADHAAR_RE.match(number):
            return CheckResult(ok=True)
        return CheckResult(ok=False, reason="an Aadhaar number should be exactly twelve digits")
    return CheckResult(ok=False, reason="I didn't catch whether that's a PAN or an Aadhaar")


def _validate_field(field: str, value: str) -> CheckResult:
    v = (value or "").strip()
    if not v:
        return CheckResult(ok=False, reason=f"I still need your {_FIELD_LABELS.get(field, field)}")
    if field == "email" and not _EMAIL_RE.match(v):
        return CheckResult(ok=False, reason="that email address doesn't look complete")
    if field == "pincode" and not _PINCODE_RE.match(v):
        return CheckResult(ok=False, reason="a pincode should be six digits")
    if field == "phone" and not _PHONE_RE.match(re.sub(r"[\s-]", "", v)):
        return CheckResult(ok=False, reason="that phone number doesn't look like a valid Indian mobile number")
    return CheckResult(ok=True)


def _reference_id(fields: dict[str, str]) -> str:
    """Deterministic reference id from the captured data — no randomness in the demo."""
    seed = "|".join(f"{k}={fields.get(k, '')}" for k in REQUIRED_FIELDS)
    digest = hashlib.sha256(seed.encode()).hexdigest()[:8].upper()
    return f"KYC-{digest}"


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    reference_id: str = ""
    reason: str = ""


def run_verification(fields: dict[str, str]) -> VerificationResult:
    """Final step: all required fields present + well-formed, plus ID format check."""
    for field in REQUIRED_FIELDS:
        check = _validate_field(field, fields.get(field, ""))
        if not check.ok:
            return VerificationResult(ok=False, reason=check.reason)

    id_check = validate_id(fields.get("idType", ""), fields.get("idNumber", ""))
    if not id_check.ok:
        return VerificationResult(ok=False, reason=id_check.reason)

    return VerificationResult(ok=True, reference_id=_reference_id(fields))
