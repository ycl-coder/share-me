# Disguise Skins and UI Fixes Design

## 1. Background and Goal

Extend the existing Public Chatroom frontend with lightweight audience-specific disguise skins, and fix three concrete UX/docs issues.

Confirmed requirements:

- Skin switcher is explicit on the page (not URL-driven).
- First release has exactly three skins: `default`, `ide`, `word`.
- Disguise depth is light theming (colors, fonts, decorative chrome), not a restructured layout per skin.
- Selected skin persists in `localStorage`.
- Already-in-room click must not rejoin/reconnect.
- Message pane must have a fixed scroll area so overflow does not push/distort the composer.
- README must document background server run with `uvicorn app.main:app --host 0.0.0.0 --port 8000`.

## 2. Scope

### 2.1 In Scope

- On-page skin selector for `default` / `ide` / `word`.
- CSS theme switching via `body[data-skin=...]`.
- Persist and restore skin from `localStorage`.
- Skip reconnect when joining the same active room with an open socket.
- CSS/layout fix so `#message-list` scrolls internally and the composer stays fixed.
- README background-run command documentation.
- Frontend contract/regression coverage for selector presence and skin attribute behavior.

### 2.2 Out of Scope

- URL query skin routing.
- Additional skins (kanban, spreadsheet, dashboard).
- Medium/heavy disguise with per-skin DOM restructuring.
- Backend protocol or API changes.
- Server-side skin preferences or accounts.

## 3. Architecture

Keep the current single-page FastAPI static frontend.

- `static/index.html`: add skin selector UI chrome.
- `static/style.css`: define shared layout fixes plus per-skin overrides under `body[data-skin]`.
- `static/chat.js`: skin apply/persist logic; same-room join guard; unchanged WebSocket protocol usage.
- `README.md`: add background run example under Run.

Backend modules and event protocol remain unchanged for this work.

## 4. Skin Design

### 4.1 Skin IDs and Labels

| ID | Label | Visual intent |
|----|-------|---------------|
| `default` | 默认 | Keep current dark teal chatroom look |
| `ide` | IDE 伪装 | Dark editor/IDE chrome, stronger monospace feel, faux tab/status bar accents |
| `word` | Word 伪装 | Light document/office feel, faux ribbon/menu bar, paper-like content surface |

### 4.2 Switching Behavior

1. User selects a skin in the UI.
2. App sets `document.body.dataset.skin` to the chosen ID.
3. App writes `localStorage["shareme.skin"] = <id>`.
4. On page load, read storage; if missing/invalid, use `default`.
5. Skin changes never clear messages, never change room membership, never reconnect WebSocket.

### 4.3 Implementation Style

- Prefer CSS custom properties overridden per `body[data-skin=...]`.
- Add only light decorative elements already present or minimal static chrome in HTML (for example a faux top strip), styled differently per skin.
- Do not fork chat markup into three templates.

## 5. UX Fixes

### 5.1 Same-room Join Guard

Before creating a new WebSocket:

- If target room equals `activeRoom` and current socket exists with `readyState === WebSocket.OPEN`, do nothing (optionally show a short status hint such as “已在该房间”).
- If socket is closed/missing, allow reconnect even for the same room name.

### 5.2 Fixed Message Scroll Region

- Chat stage remains a fixed three-band layout: header, body, composer.
- `#message-list` uses constrained height and `overflow-y: auto`.
- Growing message history scrolls inside the list and must not expand the page in a way that displaces the composer.
- MVP auto-scroll behavior: keep current “stick to bottom on new message” behavior.

### 5.3 README Background Run

Document a background launch example, including:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

and a practical background form (for example `nohup ... > chatroom.log 2>&1 &`) so operators can leave the process running on a server.

## 6. Error Handling and Boundaries

- Allowed skin values: only `default`, `ide`, `word`.
- Invalid stored values fall back to `default` and rewrite storage when possible.
- If `localStorage` throws/unavailable, keep in-memory skin switching for the session.
- Skin selector remains usable while disconnected.
- No backend fallback needed because skins are frontend-only.

## 7. Testing and Acceptance

### 7.1 Automated

- Frontend contract asserts skin selector and related IDs exist.
- Unit/DOM-level checks (lightweight) that applying a skin sets `body[data-skin]` to the expected value and rejects invalid IDs by falling back to `default`.
- Existing pytest suite remains green (no protocol regressions).

### 7.2 Manual

- Switch among three skins; confirm chat still works and room state persists.
- Refresh page; last skin restores.
- Click current room again; no reconnect flicker / no duplicate join system noise.
- Flood messages until overflow; composer stays aligned and list scrolls internally.
- README contains the host/port background run guidance.

### 7.3 Definition of Done

- Three skins selectable and persistent.
- Same-room rejoin prevented while connected.
- Message pane scroll fixed.
- README documents `uvicorn app.main:app --host 0.0.0.0 --port 8000` for server use.
- Tests and manual checks above pass.

## 8. File Impact Summary

- Modify: `static/index.html`
- Modify: `static/style.css`
- Modify: `static/chat.js`
- Modify: `README.md`
- Modify/Add: frontend contract tests under `tests/`
