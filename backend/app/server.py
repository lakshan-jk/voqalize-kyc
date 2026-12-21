"""FastAPI host for the KYC brain — the production path.

    cd backend
    uv run uvicorn app.server:app --host 0.0.0.0 --port 8080

Voqalize's voice runtime dials your ``brain_url`` verbatim with ``?session_id=``
appended — one WebSocket per session, opened just-in-time, torn down when the call
ends. Your framework owns the listener and the upgrade; it hands the SDK the
connected socket via ``run_session``.

Modeled on the SDK's own ``examples/fastapi_inbound/app.py``:
  * ``_WsChannel`` adapts Starlette's WebSocket to the SDK ``Channel`` protocol.
  * ``/voice`` accepts the upgrade, reads ``session_id`` + ``Authorization``, runs.
  * Close-code discipline: rejected token → 4000; unexpected error → 1011.
"""

from __future__ import annotations

import contextlib
import os

from fastapi import FastAPI, WebSocket
from loguru import logger
from starlette.websockets import WebSocketDisconnect

from voqalize.sdk import SessionRejected, run_session

from .brain import KYCBrain

# The voice runtime never redials an accepted socket; the close code says why.
_CLOSE_PERMANENT = 4000   # brain refused (bad auth)
_CLOSE_RETRIABLE = 1011   # brain failed unexpectedly

# Local dev signs brain tokens with a dev key — skip RS256 verification locally.
# Leave unset in production; the SDK verifies Voqalize's token with zero config.
_ALLOW_UNVERIFIED = os.environ.get("VOQAL_ALLOW_UNVERIFIED", "").lower() in ("1", "true", "yes")

app = FastAPI(title="Voqalize KYC Brain")


class _WsChannel:
    """Adapts a Starlette/FastAPI ``WebSocket`` to the SDK ``Channel`` protocol."""

    def __init__(self, ws: WebSocket) -> None:
        self._ws = ws

    async def send(self, data: bytes) -> None:
        await self._ws.send_bytes(data)

    async def recv(self) -> bytes:
        return await self._ws.receive_bytes()


@app.websocket("/voice")
async def voice(websocket: WebSocket, session_id: str) -> None:
    await websocket.accept()
    token = websocket.headers.get("Authorization")
    try:
        await run_session(
            _WsChannel(websocket),
            brain=KYCBrain,            # a fresh KYCBrain per session (holds that call's form state)
            session_id=session_id,
            token=token,
            allow_unverified=_ALLOW_UNVERIFIED,
        )
    except SessionRejected:
        logger.warning("kyc: rejected session {} (auth)", session_id)
        await websocket.close(code=_CLOSE_PERMANENT)
    except WebSocketDisconnect:
        pass  # peer closed mid-session — normal
    except Exception:
        logger.exception("kyc: session {} failed", session_id)
        with contextlib.suppress(Exception):
            await websocket.close(code=_CLOSE_RETRIABLE)
    else:
        with contextlib.suppress(Exception):
            await websocket.close()  # clean end


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
