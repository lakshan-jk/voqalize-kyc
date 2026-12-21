# Voice KYC — an in-app voice agent on Voqalize

Finish KYC **just by talking**. A visible voice agent greets the user, collects their
details conversationally, fills the on-screen form as they speak, runs verification, and
confirms — zero typing, in 60+ languages.

Built for the Voqalize challenge. [Voqalize](https://voqalize.com) runs the voice stack
(WebRTC, STT/TTS, turn-taking, on-screen avatar); we write the **Brain** (what to say +
what to show) and the app it drives.

## How it works

```
  user speaks ──▶ Voqalize voice runtime ──▶ Brain (Python)
                                               │  interpret turn (LLM)
                                               │  dispatch screen actions ──▶ browser form
                                               └─ speak reply ──────────────▶ user hears it
```

The contract between the two halves is a small set of typed **actions**
(`fill_field`, `focus_field`, `set_step`, `set_status`, `complete`), defined once in
`backend/app/actions.py` and mirrored in `frontend/lib/actions.ts`.

### Showcase features
- **Voice-first form filling** — speak your details, watch the form fill live.
- **Multi-language** — speak Hindi/Tamil/etc. mid-flow; the agent mirrors your language.
- **Edit-by-voice** — "change my city to Pune" re-fills an already-captured field.
- **Error recovery** — a bad PAN/Aadhaar is caught, explained, and re-asked.

## Run it

**Backend** (the Brain) — see [`backend/README.md`](backend/README.md):
```bash
cd backend && cp .env.example .env   # add GEMINI_API_KEY
uv sync && uv run uvicorn app.server:app --port 8080
```

**Frontend** (the app):
```bash
cd frontend && cp .env.local.example .env.local
npm install && npm run dev            # http://localhost:3000
```

The frontend ships with a **dev simulator** (`NEXT_PUBLIC_USE_SIMULATOR=true`) that runs a
scripted KYC conversation and emits the exact same actions the Brain would — so you can
build and demo the screen with **no Voqalize account**. To go live: create a Voqalize
agent, point its `brain_url` at your deployed `/voice` endpoint, wire `connectVoqalize()`
in `frontend/lib/voqalizeClient.ts`, and set `NEXT_PUBLIC_USE_SIMULATOR=false`.

## Layout

| Path | What |
|------|------|
| `backend/app/brain.py` | `KYCBrain` — the agent's logic |
| `backend/app/actions.py` | Screen-action contract (source of truth) |
| `backend/app/verification.py` | Mock, offline KYC verification |
| `backend/app/llm.py` | Per-turn LLM interpretation (Gemini) |
| `backend/app/server.py` | FastAPI WebSocket host for the Brain |
| `frontend/lib/voqalizeClient.ts` | Voqalize client adapter + dev simulator |
| `frontend/lib/useKycActions.ts` | Applies actions to form state |
| `frontend/components/` | Voice agent, stepper, KYC form UI |
