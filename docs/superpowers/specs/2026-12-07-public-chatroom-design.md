# Python Public Chatroom Design

## 1. Background and Goal

This document defines the MVP design for a browser-based public chatroom implemented with Python.

Confirmed requirements:

- Entry: browser web page.
- Identity: anonymous guests (system-assigned `Guest-xxxx` style username).
- Room model: multiple public named rooms.
- History: keep the latest 50 messages per room.
- Message governance: sensitive word filtering in MVP.
- Frontend stack: plain HTML + CSS + JavaScript.

The MVP goal is to deliver a runnable real-time chat system with clear module boundaries and basic anti-abuse controls, while keeping implementation lightweight and easy to extend.

## 2. Scope

### 2.1 In Scope (MVP)

- Join/create public named rooms.
- Real-time messaging in each room over WebSocket.
- Room-isolated history retrieval (latest 50 messages).
- Join/leave presence events.
- Sensitive word reject-on-hit policy.
- Basic per-connection rate limiting.
- Simple logging and error responses.

### 2.2 Out of Scope (MVP)

- User registration/login and role management.
- Persistent database storage.
- Multi-instance deployment consistency.
- Advanced moderation (mute/recall/admin workflow).
- Full-text search or long-term history browsing.

## 3. Architecture

Use a single-process FastAPI service with WebSocket for realtime flows and HTTP for bootstrap/query.

- Backend: FastAPI application.
- Frontend: static page assets served by FastAPI.
- Runtime state: in-memory room registry, in-memory history buffer, in-memory sensitive word set.
- Deployment shape: single node for MVP.

Benefits:

- Fast delivery for empty repository bootstrap.
- Low operational complexity.
- Easy path to later persistence and scaling upgrades.

Trade-off:

- Service restart loses in-memory room history and live connection state.

## 4. Component Design

### 4.1 File and Module Layout

- `app/main.py`: application entry, route registration, startup config loading.
- `app/models.py`: Pydantic event/data models.
- `app/room_manager.py`: room lifecycle and connection membership management.
- `app/message_store.py`: fixed-size recent-message storage (50 per room).
- `app/filter.py`: sensitive word checking and message moderation result.
- `app/rate_limit.py`: per-connection send throttle.
- `static/index.html`: chat page.
- `static/chat.js`: WebSocket client and UI rendering.
- `static/style.css`: styles.

### 4.2 Responsibilities

- `room_manager` handles create/get room, join/leave, member list, empty-room cleanup.
- `message_store` appends and trims to max history count.
- `filter` decides whether a message is allowed.
- `rate_limit` blocks bursts from one sender connection.
- `main` orchestrates event flow and keeps protocol stable.

## 5. Data Model and Constraints

### 5.1 Room and Identity

- Room name length: `1..30`.
- Room allowed charset: letters, digits, `_`, `-`.
- Guest username format: `Guest-xxxx` (4 random alnum chars).

### 5.2 Message Constraints

- Content length: `1..500` after trim.
- Empty/invalid content rejected.
- Server-generated metadata:
  - `message_id`
  - `server_timestamp`
  - `room`
  - `user`

### 5.3 History Policy

- Keep at most 50 messages per room.
- FIFO trim on append overflow.
- History delivered immediately after successful join.

## 6. Realtime Protocol

All events are JSON objects with:

- `type`: string event name.
- `payload`: event-specific object.

### 6.1 Client -> Server Events

- `send_message`
  - Payload: `room`, `user`, `content`, `client_msg_id`.
- `ping` (optional keepalive)
  - Payload: timestamp or empty object.

### 6.2 Server -> Client Events

- `join_ack`: join accepted and normalized identity info.
- `history`: latest room messages (max 50).
- `new_message`: broadcast accepted message to room members.
- `user_joined`: notify room member join.
- `user_left`: notify room member leave.
- `message_rejected`: sender-only rejection reason (sensitive word/rate limit/invalid payload).
- `error`: invalid request or server-side recoverable failure.

### 6.3 Processing Flow

1. Client connects with room/user query params.
2. Server validates params; on success, joins room and responds `join_ack`.
3. Server pushes `history`.
4. For each `send_message`:
   - Validate payload and constraints.
   - Apply sensitive word check.
   - Apply rate limit.
   - Store message in room history.
   - Broadcast `new_message` to room members.
5. On disconnect, server removes connection, broadcasts `user_left`, and cleans empty rooms.

## 7. Sensitive Word Moderation

MVP moderation policy: reject on match.

- Match strategy: case-insensitive substring match.
- Input normalization: lowercase and trim before matching.
- If matched:
  - Do not broadcast message.
  - Respond only to sender with `message_rejected` and reason code `contains_banned_words`.
- Do not expose specific matched keywords to client.

## 8. Reliability and Safety Baseline

- Connection heartbeat timeout (example: close if no activity for 60 seconds).
- Broadcast is best-effort per socket; one failing recipient must not break others.
- Disconnection cleanup always runs in `finally`.
- Simple per-connection throttling (example: max 3 messages/second).
- Structured logs include event type, room, user, and result code.

## 9. Testing Strategy

### 9.1 Unit Tests

- Room manager: join/leave integrity, member list accuracy, empty-room cleanup.
- Message store: order correctness and cap-at-50 trimming.
- Filter: positive/negative match cases and normalization behavior.
- Rate limiter: threshold trigger and recovery behavior.

### 9.2 Integration Tests

- WebSocket connect success with valid params.
- Connect rejection for invalid room/user payload.
- `join_ack` and `history` received in expected order.
- Cross-client room broadcast works for accepted messages.
- Sensitive word messages yield sender-only `message_rejected`.

### 9.3 Manual Verification

- Multi-tab browser check for concurrent users.
- Isolation check across two different rooms.
- Refresh shows latest 50 history entries.
- Disconnect/close tab updates presence and frees room when empty.

## 10. Acceptance Criteria (MVP Definition of Done)

- Anonymous guest can join/create any public named room.
- Room-scoped realtime chat is stable and reproducible.
- Per-room history strictly capped at 50 latest messages.
- Sensitive word messages are blocked and never leaked to other clients.
- Basic rate limiting and disconnect cleanup are effective.
- `README` includes startup instructions, module overview, and known MVP limits.

## 11. Future Evolution Path (Post-MVP)

- Replace in-memory history with SQLite/PostgreSQL persistence.
- Add room owner/admin model and moderation actions.
- Add message recall/edit timeline support.
- Add multi-instance scalability via pub/sub backbone.
