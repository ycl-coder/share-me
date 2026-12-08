# Public Chatroom MVP

Browser-based public chatroom built with FastAPI and WebSocket.

## Module Overview

- `app/main.py` — HTTP routes, WebSocket endpoint, and room-scoped broadcast.
- `app/room_manager.py` — Tracks members per room and connection lifecycle.
- `app/message_store.py` — In-memory per-room history capped at 50 messages.
- `app/filter.py` — Case-insensitive sensitive word rejection.
- `app/rate_limit.py` — Per-connection send throttling (3 events per second).
- `app/models.py` — Chat message schema, room validation, guest naming.
- `static/` — Browser UI (`index.html`, `chat.js`, `style.css`).

## Requirements

- Python 3.11+

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

Foreground (dev):

```bash
uvicorn app.main:app --reload
```

Server / background (bind all interfaces):

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Example with nohup:

```bash
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > chatroom.log 2>&1 &
```

Open `http://127.0.0.1:8000` or `http://<server-ip>:8000`.

## Test

```bash
pytest -v
```

## Protocol Summary

- Client sends `send_message` with `type` and `payload`.
- Server emits `join_ack`, `history`, `new_message`, `presence`, `user_joined`, `user_left`, `message_rejected`, `error`.
- HTTP `GET /api/rooms` returns active rooms with online counts and members.
- Client may send `react` with `kind=like|flower` and `target_user`.
- Server emits `announcement` to all rooms for successful reactions (marquee only).
- Server emits `react_rejected` with `reason` one of `invalid_kind`, `self_target`, `target_offline`, `rate_limited`.
- Message safety uses dual-check banned words (`app/banned_words.txt` + frontend precheck).

## Known Limitations

- In-memory data only, restart clears room history.
- No account system or permission roles.
- Single-node MVP without distributed scaling.