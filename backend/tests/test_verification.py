"""Offline tests for the mock verification — no SDK, no network, no LLM key needed.

    cd backend && uv run pytest
"""

from __future__ import annotations

from app.verification import run_verification, validate_id

_GOOD = {
    "fullName": "Lakshan Kumar",
    "dob": "1996-03-03",
    "addressLine": "12 MG Road",
    "city": "Bengaluru",
    "state": "Karnataka",
    "pincode": "560001",
    "email": "user@example.com",
    "phone": "9876543210",
    "idType": "PAN",
    "idNumber": "ABCDE1234F",
}


def test_valid_pan():
    assert validate_id("PAN", "ABCDE1234F").ok
    assert validate_id("pan", " abcde1234f ").ok  # normalized


def test_invalid_pan():
    r = validate_id("PAN", "AB1234")
    assert not r.ok and r.reason


def test_valid_aadhaar():
    assert validate_id("AADHAAR", "123412341234").ok


def test_invalid_aadhaar():
    assert not validate_id("AADHAAR", "1234").ok


def test_full_verification_passes_and_is_deterministic():
    r1 = run_verification(dict(_GOOD))
    r2 = run_verification(dict(_GOOD))
    assert r1.ok and r1.reference_id.startswith("KYC-")
    assert r1.reference_id == r2.reference_id  # no randomness


def test_verification_reports_missing_field():
    data = dict(_GOOD)
    data["email"] = ""
    r = run_verification(data)
    assert not r.ok and "email" in r.reason


def test_verification_rejects_bad_pincode():
    data = dict(_GOOD)
    data["pincode"] = "12"
    r = run_verification(data)
    assert not r.ok and "pincode" in r.reason
