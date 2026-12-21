"""The brain's model call — turn one user utterance into a structured plan.

Voqalize runs the voice; we run the model. This module hides the provider behind a
single function, ``interpret_turn``, so ``brain.py`` only deals in typed plans and
never touches the SDK client. Default provider is Google Gemini (what the official
Voqalize demos use); swap the client here to use another provider.

The model is asked to return STRICT JSON — a ``TurnPlan`` — describing what to say,
which fields to fill/edit, where to focus next, and the detected language. We extract
rather than free-generate so the screen stays in sync with the voice.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from google import genai
from google.genai import types
from loguru import logger

from .verification import REQUIRED_FIELDS

_MODEL = os.environ.get("KYC_MODEL", "gemini-2.0-flash")

# One client per process. google-genai reads GEMINI_API_KEY / GOOGLE_API_KEY.
_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
            raise RuntimeError(
                "No LLM key: set GEMINI_API_KEY (see backend/.env.example). "
                "Voqalize runs the voice, but the brain needs a model."
            )
        _client = genai.Client()
    return _client


@dataclass
class FieldUpdate:
    field: str
    value: str


@dataclass
class TurnPlan:
    """The model's structured reading of one user turn."""

    reply: str                               # what the agent should say, in the user's language
    updates: list[FieldUpdate] = field(default_factory=list)
    focus: str | None = None                 # next field to collect, or None
    intent: str = "provide"                  # consent | provide | edit | verify | confirm | smalltalk
    language: str = "en"                     # BCP-47-ish, detected from the user's speech


_FIELDS_DOC = """
fullName, dob (date of birth), addressLine (street/building), city, state,
pincode (6 digits), email, phone (Indian mobile), idType ("PAN" or "AADHAAR"),
idNumber
""".strip()

_SYSTEM = f"""
You are Ava, a warm, concise KYC onboarding assistant speaking with a user by voice.
Your job: collect the user's KYC details conversationally, one or two at a time, and
emit a strict JSON plan for each user turn. Do NOT invent values the user didn't give.

The fields to collect (keys you must use verbatim):
{_FIELDS_DOC}

Rules:
- Mirror the user's LANGUAGE. If they speak in Hindi/Tamil/etc., set "language" to that
  (BCP-47-ish, e.g. "hi", "ta") and write "reply" in that language. Field VALUES stay in
  the Latin script the system expects (names/emails/numbers as spoken).
- Only put a field in "updates" when the user actually provided or corrected it this turn.
- For an edit/correction ("change my city to Pune"), set intent="edit" and include the
  updated field in "updates".
- Set "focus" to the single next field you still need, or null if everything is collected.
- intent is one of: consent (user agrees to start), provide (gave info), edit (corrected
  something), verify (asked to verify / all done), confirm (final yes), smalltalk.
- Keep "reply" to one or two short spoken sentences. Acknowledge what you captured, then
  ask for the next thing.

Return ONLY a JSON object with keys: reply (string), updates (array of {{field, value}}),
focus (string or null), intent (string), language (string). No markdown, no prose outside JSON.
""".strip()


def _context_block(fields: dict[str, str], step: str) -> str:
    collected = {k: v for k, v in fields.items() if v}
    missing = [k for k in REQUIRED_FIELDS if not fields.get(k)]
    return (
        f"Current step: {step}\n"
        f"Already collected: {json.dumps(collected, ensure_ascii=False) or '{}'}\n"
        f"Still missing: {missing}"
    )


def interpret_turn(user_text: str, fields: dict[str, str], step: str, language: str) -> TurnPlan:
    """Call the model and parse its JSON plan. Falls back gracefully on bad output."""
    client = _get_client()
    prompt = (
        f"{_context_block(fields, step)}\n"
        f"Preferred language so far: {language}\n\n"
        f'User said: "{user_text}"\n\n'
        "Produce the JSON plan."
    )
    try:
        resp = client.models.generate_content(
            model=_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=_SYSTEM,
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        data = json.loads(resp.text)
    except Exception as exc:  # noqa: BLE001 — never let a model hiccup kill the turn
        logger.exception("llm: interpret_turn failed: {}", exc)
        return TurnPlan(
            reply="Sorry, I didn't quite catch that — could you say it again?",
            intent="smalltalk",
            language=language,
        )

    updates = [
        FieldUpdate(field=u["field"], value=str(u["value"]))
        for u in data.get("updates", [])
        if isinstance(u, dict) and u.get("field") and u.get("value") not in (None, "")
    ]
    return TurnPlan(
        reply=str(data.get("reply", "")).strip() or "Okay.",
        updates=updates,
        focus=data.get("focus") or None,
        intent=str(data.get("intent", "provide")),
        language=str(data.get("language", language)) or language,
    )
