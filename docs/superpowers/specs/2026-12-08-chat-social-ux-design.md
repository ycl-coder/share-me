# Chat Social UX Design

## 1. Background and Goal

Extend the existing Public Chatroom with stronger message safety checks and social UX features, without changing the single-process FastAPI + WebSocket architecture.

Confirmed requirements:

1. Strengthen message safety: expand banned-word list and dual-check (frontend precheck + backend authority).
2. Render the current user's messages on the right.
3. Support `@user` with room-member autocomplete and highlight rendering.
4. Flash the browser tab title for new messages only when the page is hidden.
5. Support like and flower reactions targeting online users in the current room member list.
6. Broadcast like/flower announcements to all connected clients as a top marquee only (not into chat history).

## 2. Scope

### 2.1 In Scope

- Externalize and expand banned words (for example `app/banned_words.txt`).
- Frontend local sensitive-word precheck before send; backend remains final reject authority.
- Message bubble alignment: `mine` (right) vs `theirs` (left).
- `@` autocomplete from current room online members; highlight `@Guest-xxxx` in rendered messages.
- Optional `mentions` field on `send_message` / `new_message`; server filters mentions to in-room online members.
- Tab-title unread flash when `document.visibilityState === "hidden"`; restore on visible.
- Member-list actions: like and flower for other online users.
- New WebSocket events: `react`, `announcement`, `react_rejected`.
- Global `broadcast_all` for announcements across rooms; announcements are not stored in message history.

### 2.2 Out of Scope

- Account system / durable reaction ledger.
- Desktop Notification API / OS permission prompts.
- Gift economy, flower inventory, payments.
- Medium/heavy moderation beyond banned-word reject.
- Redis or multi-instance announcement fan-out.

## 3. Architecture

Keep the current single FastAPI process and in-memory room/socket maps.

- `app/filter.py` + banned-word file: load expanded word set at startup.
- `app/main.py`:
  - extend `send_message` handling for mentions validation
  - add `react` handling
  - add `broadcast_all` for cross-room announcements
- `static/chat.js` / `index.html` / `style.css`:
  - bubble layout, mention UI, tab title notifier, member reaction buttons, marquee bar

No database and no new network dependency.

## 4. Protocol

All events remain JSON `{ "type": string, "payload": object }`.

### 4.1 Extended chat send

Client -> server `send_message`:

```json
{
  "type": "send_message",
  "payload": {
    "room": "lobby",
    "user": "Guest-ab12",
    "content": "hi @Guest-cd34",
    "client_msg_id": "...",
    "mentions": ["Guest-cd34"]
  }
}
```

Server processing order:

1. Trim/validate content length `1..500`.
2. Banned-word check -> `message_rejected` if hit.
3. Rate limit -> `message_rejected` if limited.
4. Normalize `mentions`: keep only unique names that are currently online in this room; drop others.
5. Append to room history and broadcast room-scoped `new_message` (include normalized `mentions`).

### 4.2 Reactions

Client -> server `react`:

```json
{
  "type": "react",
  "payload": {
    "kind": "like",
    "target_user": "Guest-cd34"
  }
}
```

`kind` allowed values: `like` | `flower`.

Server rules:

- Reject if `kind` invalid.
- Reject if `target_user` equals actor guest name (`react_rejected`, reason `self_target`).
- Reject if target is not currently online in any room (`react_rejected`, reason `target_offline`).
- Apply a light per-connection react throttle (example: max 2/second).
- On success, do **not** write chat history; `broadcast_all` an `announcement`.

Server -> all clients `announcement`:

```json
{
  "type": "announcement",
  "payload": {
    "kind": "flower",
    "from_user": "Guest-ab12",
    "target_user": "Guest-cd34",
    "text": "Guest-ab12 给 Guest-cd34 送了一朵花",
    "server_timestamp": "..."
  }
}
```

## 5. Frontend UX

### 5.1 Message layout

- Compare `payload.user` to local `activeUser`.
- Own messages use CSS class `mine` (right aligned).
- Others use `theirs` (left aligned).
- System/status lines stay full-width.

### 5.2 Mentions

- Typing `@` opens a candidate list from current room members (excluding self optional).
- Keyboard: ArrowUp/ArrowDown + Enter, Escape closes, click inserts `@Name ` .
- Render message content with highlighted mention tokens matching `@Guest-[A-Za-z0-9]{4}` (and any validated mentions list).

### 5.3 Tab title notifier

- On `new_message` from others while `document.hidden` is true, alternate `document.title` between baseline title and a short unread cue (for example `(有新消息) Public Chatroom`).
- On `visibilitychange` to visible, stop timer and restore baseline title.
- Own messages and announcements do not drive the unread title flash in MVP.

### 5.4 Member reactions and marquee

- Each other member row shows Like and Flower actions.
- Self row hides/disables reaction actions.
- Page top hosts a single marquee strip.
- Incoming `announcement` events enqueue; UI shows one scrolling item at a time (or short queue), then dismisses.
- Announcements never append into `#message-list` / history.

## 6. Safety Dual-Check

- Backend loads banned words from file into `SensitiveWordFilter` (case-insensitive substring, reject-on-match, no keyword echo).
- Frontend keeps a mirrored lightweight word list (or fetches a static copy) for precheck UX only.
- Security boundary remains server-side; client precheck is convenience.

## 7. Error Handling and Boundaries

- Invalid/offline mentions are dropped; message still sends if content otherwise valid.
- `react_rejected` reasons: `invalid_kind`, `self_target`, `target_offline`, `rate_limited`.
- Announcement state is memory-only; restart clears marquee queue.
- No persistence of likes/flowers counts beyond ephemeral announcements.
- Rate limit chat and react independently enough to prevent spam without blocking normal chat.

## 8. Testing and Acceptance

### 8.1 Automated

- Filter tests cover expanded word loading / match behavior.
- WS tests: `send_message` with mentions normalization.
- WS tests: `react` success yields cross-room `announcement`; history unchanged.
- WS tests: self-react and offline target rejected.
- Frontend contract tests for mine/theirs classes, marquee element, mention popup hooks, member reaction controls.

### 8.2 Manual

- Own bubbles appear on the right.
- `@` autocomplete inserts members and highlights in transcript.
- Switch away from tab, receive message, title flashes; return restores title.
- Like/flower from room A appears as marquee in room B client; no new chat line.
- Banned word blocked by client precheck and by server if client bypassed.

### 8.3 Definition of Done

- All six confirmed requirements behave as specified.
- Existing room isolation, 50-message history cap, and chat rate limit remain green.
- README protocol summary updated for `react` / `announcement` / dual-check notes.

## 9. File Impact Summary

- Modify: `app/filter.py`, `app/main.py`, `app/models.py` (if needed)
- Create: `app/banned_words.txt` (or equivalent)
- Modify: `static/index.html`, `static/chat.js`, `static/style.css`, `README.md`
- Add/Modify: focused tests under `tests/`
