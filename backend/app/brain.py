"""KYCBrain — the voice agent's brain.

Subclasses the raw ``voqalize.sdk.Brain`` (``greet`` + ``on_user_message``). Per turn:

1. ask the model to interpret what the user said (``interpret_turn`` → ``TurnPlan``);
2. apply any field updates to our mirror and ``dispatch`` ``FillField`` for each
   (this is also how "edit-by-voice" works — a FillField on an already-filled field);
3. move the stepper and highlight the next field;
4. when everything is collected (or the user asks), run the mock verification and
   dispatch the pending → valid/invalid status, then ``Complete`` on success;
5. speak the reply (``SpeechStart`` / ``SpeechChunk`` / ``SpeechEnd``).

The three showcase extras live here: language mirroring (plan.language, carried on
``self.language``), edit-by-voice (step 2), and error recovery (ID format + final
verification both re-ask with a spoken reason).
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from loguru import logger
from voqalize.sdk import Brain, Session, Speech, SpeechChunk, SpeechEnd, SpeechStart, UserMessage

from .actions import Complete, FillField, FocusField, SetStatus, SetStep
from .llm import interpret_turn
from .verification import REQUIRED_FIELDS, run_verification, validate_id


class KYCBrain(Brain):
    """Greets, then drives a voice-first KYC onboarding flow on the user's screen."""

    def __init__(self) -> None:
        # Per-session state — the brain's own mirror of the form.
        self.fields: dict[str, str] = {}
        self.step: str = "greet"
        self.language: str = "en"
        self.started: bool = False

    # ─── lifecycle ────────────────────────────────────────────────────────────

    async def greet(self, session: Session) -> str:
        logger.info("kyc: session {} started", session.id)
        session.dispatch(SetStep(step="greet"))
        return (
            "Hi, I'm Ava — I'll help you finish your KYC just by talking, no typing. "
            "Shall we start? You can speak in whichever language you're comfortable with."
        )

    async def on_user_message(
        self, session: Session, msg: UserMessage
    ) -> AsyncGenerator[Speech, None]:
        logger.info("kyc: heard {!r}", msg.text)
        plan = interpret_turn(msg.text, self.fields, self.step, self.language)
        self.language = plan.language

        # 1) Apply + mirror field updates; each one drives the screen.
        for upd in plan.updates:
            if upd.field not in _ALL_FIELDS:
                continue
            self.fields[upd.field] = upd.value
            session.dispatch(FillField(field=upd.field, value=upd.value))  # type: ignore[arg-type]

        # 2) Move the stepper to reflect where we are now.
        self._advance_step(session)

        # 3) Early error recovery: if an ID number just arrived, format-check it now.
        extra = self._check_captured_id(session, plan)

        # 4) Verify when everything's in, or when the user explicitly asks.
        reply = plan.reply
        if self._all_collected() and plan.intent in ("provide", "verify", "confirm", "edit"):
            reply = self._verify_and_finish(session, plan.reply)
        elif plan.focus and plan.focus in _ALL_FIELDS:
            session.dispatch(FocusField(field=plan.focus))  # type: ignore[arg-type]

        if extra:
            reply = f"{extra} {reply}".strip()

        # 5) Speak.
        yield SpeechStart()
        yield SpeechChunk(reply)
        yield SpeechEnd()

    # ─── helpers ────────────────────────────────────────────────────────────────

    def _all_collected(self) -> bool:
        return all(self.fields.get(f) for f in REQUIRED_FIELDS)

    def _advance_step(self, session: Session) -> None:
        has_identity = any(self.fields.get(f) for f in _DETAIL_FIELDS)
        has_id = bool(self.fields.get("idType") or self.fields.get("idNumber"))
        if self._all_collected():
            target = "verify"
        elif has_id:
            target = "id"
        elif has_identity or self.started:
            target = "details"
        else:
            target = "greet"
        self.started = True
        if target != self.step:
            self.step = target
            session.dispatch(SetStep(step=target))  # type: ignore[arg-type]

    def _check_captured_id(self, session: Session, plan) -> str:
        """If the ID number was just provided, validate its format immediately."""
        just_set_id = any(u.field == "idNumber" for u in plan.updates)
        if not just_set_id:
            return ""
        result = validate_id(self.fields.get("idType", ""), self.fields.get("idNumber", ""))
        if result.ok:
            session.dispatch(SetStatus(target="idNumber", state="valid"))
            return ""
        # Error recovery: clear the bad value, mark invalid, re-ask with the reason.
        self.fields.pop("idNumber", None)
        session.dispatch(SetStatus(target="idNumber", state="invalid", message=result.reason))
        session.dispatch(FocusField(field="idNumber"))
        return f"Hmm, {result.reason}. Could you read your ID number out again?"

    def _verify_and_finish(self, session: Session, reply: str) -> str:
        session.dispatch(SetStep(step="verify"))
        session.dispatch(SetStatus(target="verification", state="pending", message="Verifying…"))
        result = run_verification(self.fields)
        if result.ok:
            session.dispatch(SetStatus(target="verification", state="valid"))
            session.dispatch(SetStep(step="done"))
            session.dispatch(Complete(success=True, reference_id=result.reference_id))
            self.step = "done"
            return (
                f"All done — your KYC is verified. Your reference number is "
                f"{_spell_reference(result.reference_id)}. Thanks for your time!"
            )
        # Verification failed — re-ask for the offending field.
        session.dispatch(SetStatus(target="verification", state="invalid", message=result.reason))
        return f"Almost there — {result.reason}. Could you give me that again?"


# Fields that belong to the "details" step (vs. the ID step).
_DETAIL_FIELDS = ("fullName", "dob", "addressLine", "city", "state", "pincode", "email", "phone")
_ALL_FIELDS = set(REQUIRED_FIELDS)


def _spell_reference(ref: str) -> str:
    """Make a reference id easier for TTS to read clearly, char by char."""
    return ", ".join(ref)
