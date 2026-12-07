import json
import logging
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.filter import SensitiveWordFilter
from app.message_store import MessageStore
from app.models import ChatMessage, now_iso, normalize_guest_name, validate_room_name
from app.rate_limit import RateLimiter
from app.room_manager import RoomManager

_MESSAGE_CONTENT_MIN_LEN = 1
_MESSAGE_CONTENT_MAX_LEN = 500
_HISTORY_LIMIT = 50

_logger = logging.getLogger(__name__)


def _log_ws_event(
    event_type: str,
    *,
    room: str,
    user: str,
    result_code: str,
) -> None:
    _logger.info(
        json.dumps(
            {
                "event_type": event_type,
                "room": room,
                "user": user,
                "result_code": result_code,
            }
        )
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Public Chatroom")
    static_dir = Path(__file__).resolve().parent.parent / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    room_manager = RoomManager()
    store = MessageStore(limit=_HISTORY_LIMIT)
    text_filter = SensitiveWordFilter({"badword"})
    limiter = RateLimiter(max_events=3, window_seconds=1.0)
    sockets: dict[str, WebSocket] = {}
    socket_meta: dict[str, tuple[str, str]] = {}

    async def broadcast(
        room: str, event: dict, *, skip_conn: str | None = None
    ) -> None:
        for cid, ws in list(sockets.items()):
            if cid == skip_conn:
                continue
            meta = socket_meta.get(cid)
            if not meta:
                continue
            ws_room, _ = meta
            if ws_room != room:
                continue
            try:
                await ws.send_text(json.dumps(event))
            except Exception:
                continue

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(static_dir / "index.html", media_type="text/html")

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.websocket("/ws")
    async def ws_endpoint(websocket: WebSocket, room: str, user: str) -> None:
        await websocket.accept()
        if not validate_room_name(room):
            guest_raw = normalize_guest_name(user)
            _log_ws_event(
                "join",
                room=room,
                user=guest_raw,
                result_code="invalid_room",
            )
            await websocket.send_json(
                {"type": "error", "payload": {"reason": "invalid_room"}}
            )
            await websocket.close()
            return
        guest = normalize_guest_name(user)
        conn_id = uuid.uuid4().hex
        sockets[conn_id] = websocket
        socket_meta[conn_id] = (room, guest)
        room_manager.join(room, guest, conn_id)
        _log_ws_event("join", room=room, user=guest, result_code="ok")
        await websocket.send_json(
            {"type": "join_ack", "payload": {"room": room, "user": guest}}
        )
        await websocket.send_json(
            {
                "type": "history",
                "payload": {
                    "room": room,
                    "messages": [msg.model_dump() for msg in store.recent(room)],
                },
            }
        )
        await broadcast(
            room,
            {"type": "user_joined", "payload": {"room": room, "user": guest}},
            skip_conn=conn_id,
        )
        try:
            while True:
                event = await websocket.receive_json()
                if event.get("type") != "send_message":
                    continue
                payload = event.get("payload", {})
                content = str(payload.get("content", "")).strip()
                content_len = len(content)
                if not (
                    _MESSAGE_CONTENT_MIN_LEN
                    <= content_len
                    <= _MESSAGE_CONTENT_MAX_LEN
                ):
                    _log_ws_event(
                        "send",
                        room=room,
                        user=guest,
                        result_code="invalid_content",
                    )
                    await websocket.send_json(
                        {
                            "type": "message_rejected",
                            "payload": {"reason": "invalid_content"},
                        }
                    )
                    continue
                if text_filter.contains_banned_words(content):
                    _log_ws_event(
                        "send",
                        room=room,
                        user=guest,
                        result_code="contains_banned_words",
                    )
                    await websocket.send_json(
                        {
                            "type": "message_rejected",
                            "payload": {
                                "reason": "contains_banned_words",
                                "client_msg_id": payload.get("client_msg_id"),
                            },
                        }
                    )
                    continue
                if not limiter.allow(conn_id, time.monotonic()):
                    _log_ws_event(
                        "send",
                        room=room,
                        user=guest,
                        result_code="rate_limited",
                    )
                    await websocket.send_json(
                        {
                            "type": "message_rejected",
                            "payload": {"reason": "rate_limited"},
                        }
                    )
                    continue
                msg = ChatMessage(
                    message_id=uuid.uuid4().hex,
                    room=room,
                    user=guest,
                    content=content,
                    server_timestamp=now_iso(),
                )
                store.append(room, msg)
                _log_ws_event("send", room=room, user=guest, result_code="ok")
                await broadcast(
                    room, {"type": "new_message", "payload": msg.model_dump()}
                )
        except WebSocketDisconnect:
            pass
        finally:
            _log_ws_event("disconnect", room=room, user=guest, result_code="ok")
            limiter.evict(conn_id)
            room_manager.leave(room, conn_id)
            sockets.pop(conn_id, None)
            socket_meta.pop(conn_id, None)
            await broadcast(
                room, {"type": "user_left", "payload": {"room": room, "user": guest}}
            )

    return app


app = create_app()