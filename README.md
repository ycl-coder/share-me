# Public Chatroom MVP

Browser-based public chatroom built with FastAPI and WebSocket.

## Requirements

- Python 3.11+

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

## Test

```bash
pytest -v
```

## Protocol Summary

- Client sends `send_message` with `type` and `payload`.
- Server emits `join_ack`, `history`, `new_message`, `message_rejected`, `error`.

## Known Limitations

- In-memory data only, restart clears room history.
- No account system or permission roles.
- Single-node MVP without distributed scaling.