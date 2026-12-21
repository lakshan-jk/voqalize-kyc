"""The screen-action contract — the backbone of the demo.

The brain *decides*; the frontend *renders*. Each action below is a small, typed
payload the brain dispatches with ``session.dispatch(action)``; the Voqalize voice
runtime relays it to the browser over the data channel, where the Next.js client's
``useKycActions`` hook switches on ``kind`` and applies it to form state.

Keep this file and the frontend's action types in lockstep — this is the single
source of truth. Actions subclass ``voqalize.sdk.Action`` (a pydantic model); we add
an explicit ``kind`` discriminator so the frontend never has to guess the type from
the SDK envelope.

Field keys here match the frontend form field names exactly.
"""

from __future__ import annotations

from typing import Literal

from voqalize.sdk import Action

# The ordered steps of the KYC stepper. The frontend renders these in order.
Step = Literal["greet", "details", "id", "verify", "done"]

# The form fields the agent can fill. Kept flat and string-typed so the voice
# round-trip stays simple; the frontend owns labels and formatting.
FieldKey = Literal[
    "fullName",
    "dob",            # date of birth, ISO-ish or spoken ("3rd March 1996")
    "addressLine",
    "city",
    "state",
    "pincode",
    "email",
    "phone",
    "idType",         # "PAN" | "AADHAAR"
    "idNumber",
]

StatusTarget = Literal[
    "fullName", "dob", "addressLine", "city", "state", "pincode",
    "email", "phone", "idType", "idNumber", "verification",
]
StatusState = Literal["pending", "valid", "invalid"]


class FillField(Action):
    """Write a captured value into a form field (also used for edit-by-voice)."""

    kind: Literal["fill_field"] = "fill_field"
    field: FieldKey
    value: str


class FocusField(Action):
    """Highlight the field currently being collected, so the user sees where we are."""

    kind: Literal["focus_field"] = "focus_field"
    field: FieldKey


class SetStep(Action):
    """Advance (or move) the stepper: greet → details → id → verify → done."""

    kind: Literal["set_step"] = "set_step"
    step: Step


class SetStatus(Action):
    """Set the validation/verification state of a field or the overall verification.

    ``message`` carries the human-readable reason the agent also speaks, so the
    screen and the voice stay in agreement (e.g. an invalid PAN format)."""

    kind: Literal["set_status"] = "set_status"
    target: StatusTarget
    state: StatusState
    message: str = ""


class Complete(Action):
    """Final confirmation. On success the frontend shows the reference id."""

    kind: Literal["complete"] = "complete"
    success: bool
    reference_id: str = ""


# Convenience export — every action type, if the frontend or tests want to iterate.
KYC_ACTIONS = (FillField, FocusField, SetStep, SetStatus, Complete)
