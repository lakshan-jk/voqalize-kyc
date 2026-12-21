# KYC Brain (backend)

The Python **Brain** for the Voqalize KYC onboarding agent. Voqalize runs the voice
stack (WebRTC, STT/TTS, turn-taking, avatar); this process receives each finished user
turn as text and returns **what to say** + **what to show on screen** (actions).

## Layout

| File | Role |
|------|------|
| `app/actions.py` | The screen-action contract (`FillField`, `FocusField`, `SetStep`, `SetStatus`, `Complete`). Single source of truth, mirrored by the frontend. |
| `app/verification.py` | Mock, offline KYC verification — ID format checks + final pass/fail + deterministic reference id. |
| `app/llm.py` | The model call: turns one user utterance into a structured `TurnPlan` (Gemini by default). |
| `app/brain.py` | `KYCBrain` — ties the plan to dispatched actions and spoken replies. |
| `app/server.py` | FastAPI host: `/voice` WebSocket (`run_session`) + `/healthz`. |
| `tests/` | Offline tests for verification (no SDK/key needed). |

## Setup

```bash
cd backend
cp .env.example .env            # add your GEMINI_API_KEY
uv sync                         # or: pip install -e .
```

## Run

```bash
uv run uvicorn app.server:app --host 0.0.0.0 --port 8080
```

Point your Voqalize agent's `brain_url` at `ws://<host>:8080/voice` (the runtime appends
`?session_id=`). For **local dev** keep `VOQAL_ALLOW_UNVERIFIED=true`; unset it in production
so the SDK verifies Voqalize's RS256 token with zero config.

## Test

```bash
uv run pytest          # verification logic, fully offline
```

## Notes

- `voqalize-agent-sdk` is alpha — pin the version you develop against in `pyproject.toml`
  and sanity-check the `Brain` / `run_session` / `Action` signatures against the installed
  package (this code targets the API shown in `voqalize/voqalize` `examples/`).
- A fresh `KYCBrain` is created per session, so each call keeps its own form state.
