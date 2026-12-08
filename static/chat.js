const statusText = document.getElementById("status-text");
const roomNameInput = document.getElementById("room-name");
const joinButton = document.getElementById("join-button");
const messageList = document.getElementById("message-list");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const roomList = document.getElementById("room-list");
const roomEmpty = document.getElementById("room-empty");
const roomTotal = document.getElementById("room-total");
const memberList = document.getElementById("member-list");
const onlineCount = document.getElementById("online-count");
const activeRoomTitle = document.getElementById("active-room-title");
const SKIN_STORAGE_KEY = "shareme.skin";
const ALLOWED_SKINS = new Set(["default", "ide", "word"]);
const skinSelect = document.getElementById("skin-select");
const mentionPopup = document.getElementById("mention-popup");
const announcementMarquee = document.getElementById("announcement-marquee");
const announcementText = document.getElementById("announcement-text");

let socket = null;
let activeRoom = "";
let activeUser = "";
let bannedWords = new Set();
let currentMembers = [];
let mentionIndex = 0;
let mentionCandidates = [];
let lastMentionFilterKey = "";

const BASE_TITLE = document.title;
let titleFlashTimer = null;
const announcementQueue = [];
let announcementBusy = false;

function startTitleFlash() {
  if (!document.hidden) {
    return;
  }
  if (titleFlashTimer) {
    return;
  }
  let on = false;
  titleFlashTimer = setInterval(() => {
    on = !on;
    document.title = on ? `(有新消息) ${BASE_TITLE}` : BASE_TITLE;
  }, 1000);
}

function stopTitleFlash() {
  if (titleFlashTimer) {
    clearInterval(titleFlashTimer);
    titleFlashTimer = null;
  }
  document.title = BASE_TITLE;
}

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    stopTitleFlash();
  }
});

async function loadBannedWords() {
  try {
    const res = await fetch("/static/banned_words.txt");
    const text = await res.text();
    bannedWords = new Set(
      text
        .split(/\r?\n/)
        .map((w) => w.trim().toLowerCase())
        .filter((w) => w && !w.startsWith("#"))
    );
  } catch (_err) {
    bannedWords = new Set();
  }
}

function containsBannedWords(content) {
  const normalized = content.trim().toLowerCase();
  for (const word of bannedWords) {
    if (normalized.includes(word)) {
      return true;
    }
  }
  return false;
}

function normalizeSkin(value) {
  return ALLOWED_SKINS.has(value) ? value : "default";
}

function applySkin(skinId) {
  const skin = normalizeSkin(skinId);
  document.body.dataset.skin = skin;
  if (skinSelect) {
    skinSelect.value = skin;
  }
  try {
    localStorage.setItem(SKIN_STORAGE_KEY, skin);
  } catch (_err) {
    // Ignore persistence failures; keep session skin.
  }
}

function loadStoredSkin() {
  try {
    return normalizeSkin(localStorage.getItem(SKIN_STORAGE_KEY) || "default");
  } catch (_err) {
    return "default";
  }
}

function appendLine(text, className = "") {
  const li = document.createElement("li");
  if (className) {
    li.className = className;
  }
  li.textContent = text;
  messageList.appendChild(li);
  messageList.scrollTop = messageList.scrollHeight;
}

function appendChatMessage(user, content) {
  const li = document.createElement("li");
  li.className = user === activeUser ? "mine" : "theirs";
  const who = document.createElement("span");
  who.className = "who";
  who.textContent = user;
  const body = document.createElement("span");
  body.appendChild(highlightMentions(content));
  li.appendChild(who);
  li.appendChild(body);
  messageList.appendChild(li);
  messageList.scrollTop = messageList.scrollHeight;
}

function extractMentionQuery(value, caret) {
  const before = value.slice(0, caret);
  const match = before.match(/@([A-Za-z0-9_-]*)$/);
  if (!match) {
    return null;
  }
  return { query: match[1], start: caret - match[0].length };
}

function showMentionPopup(candidates) {
  if (!mentionPopup) {
    return;
  }
  mentionCandidates = candidates;
  mentionPopup.innerHTML = "";
  if (!candidates.length) {
    mentionPopup.hidden = true;
    return;
  }
  if (mentionIndex >= candidates.length) {
    mentionIndex = candidates.length > 0 ? candidates.length - 1 : 0;
  }
  candidates.forEach((name, idx) => {
    const li = document.createElement("li");
    li.textContent = name;
    if (idx === mentionIndex) {
      li.className = "active";
    }
    li.addEventListener("mousedown", (evt) => {
      evt.preventDefault();
      insertMention(name);
    });
    mentionPopup.appendChild(li);
  });
  mentionPopup.hidden = false;
}

function hideMentionPopup() {
  if (!mentionPopup) {
    return;
  }
  mentionPopup.hidden = true;
  mentionCandidates = [];
  mentionIndex = 0;
  lastMentionFilterKey = "";
}

function insertMention(name) {
  const caret = messageInput.selectionStart;
  const info = extractMentionQuery(messageInput.value, caret);
  if (!info) {
    return;
  }
  const before = messageInput.value.slice(0, info.start);
  const after = messageInput.value.slice(caret);
  const token = `@${name} `;
  messageInput.value = `${before}${token}${after}`;
  const nextCaret = before.length + token.length;
  messageInput.setSelectionRange(nextCaret, nextCaret);
  hideMentionPopup();
  messageInput.focus();
}

function highlightMentions(text) {
  const frag = document.createDocumentFragment();
  const re = /(@Guest-[A-Za-z0-9]{4})/g;
  let last = 0;
  let match;
  while ((match = re.exec(text)) !== null) {
    if (match.index > last) {
      frag.appendChild(document.createTextNode(text.slice(last, match.index)));
    }
    const mark = document.createElement("span");
    mark.className = "mention";
    mark.textContent = match[1];
    frag.appendChild(mark);
    last = match.index + match[1].length;
  }
  if (last < text.length) {
    frag.appendChild(document.createTextNode(text.slice(last)));
  }
  return frag;
}

function renderMentionCandidates() {
  const caret = messageInput.selectionStart;
  const info = extractMentionQuery(messageInput.value, caret);
  if (!info) {
    hideMentionPopup();
    return;
  }
  const query = info.query.toLowerCase();
  const candidates = currentMembers.filter((name) => {
    if (name === activeUser) {
      return false;
    }
    if (query === "") {
      return true;
    }
    return name.toLowerCase().includes(query);
  });
  const filterKey = `${query}\0${candidates.join("\0")}`;
  if (filterKey !== lastMentionFilterKey) {
    mentionIndex = 0;
    lastMentionFilterKey = filterKey;
  }
  showMentionPopup(candidates);
}

function isMentionPopupOpen() {
  return mentionPopup && !mentionPopup.hidden && mentionCandidates.length > 0;
}

function acceptMentionSelection() {
  if (!isMentionPopupOpen()) {
    return false;
  }
  const name = mentionCandidates[mentionIndex];
  if (name) {
    insertMention(name);
  }
  return true;
}

function sendReact(kind, targetUser) {
  if (!socket || socket.readyState !== WebSocket.OPEN) {
    return;
  }
  socket.send(
    JSON.stringify({
      type: "react",
      payload: { kind, target_user: targetUser },
    })
  );
}

function enqueueAnnouncement(text) {
  announcementQueue.push(text);
  pumpAnnouncement();
}

function pumpAnnouncement() {
  if (announcementBusy || !announcementQueue.length || !announcementMarquee) {
    return;
  }
  announcementBusy = true;
  const text = announcementQueue.shift();
  if (announcementText) {
    announcementText.textContent = text;
  }
  announcementMarquee.hidden = false;
  announcementMarquee.classList.remove("run");
  void announcementMarquee.offsetWidth;
  announcementMarquee.classList.add("run");
  setTimeout(() => {
    announcementMarquee.hidden = true;
    announcementBusy = false;
    pumpAnnouncement();
  }, 4000);
}

function renderPresence(presence) {
  if (!presence) {
    return;
  }
  currentMembers = [...(presence.members || [])];
  onlineCount.textContent = String(presence.online_count || 0);
  memberList.innerHTML = "";
  for (const member of presence.members || []) {
    const li = document.createElement("li");
    const name = document.createElement("span");
    name.className = "member-name";
    name.textContent = member;
    li.appendChild(name);
    if (member !== activeUser) {
      const actions = document.createElement("span");
      actions.className = "member-actions";
      const likeBtn = document.createElement("button");
      likeBtn.type = "button";
      likeBtn.className = "react-btn";
      likeBtn.dataset.kind = "like";
      likeBtn.textContent = "赞";
      likeBtn.addEventListener("click", () => sendReact("like", member));
      const flowerBtn = document.createElement("button");
      flowerBtn.type = "button";
      flowerBtn.className = "react-btn";
      flowerBtn.dataset.kind = "flower";
      flowerBtn.textContent = "花";
      flowerBtn.addEventListener("click", () => sendReact("flower", member));
      actions.appendChild(likeBtn);
      actions.appendChild(flowerBtn);
      li.appendChild(actions);
    }
    memberList.appendChild(li);
  }
}

function renderRooms(rooms) {
  roomList.innerHTML = "";
  roomTotal.textContent = String(rooms.length);
  roomEmpty.hidden = rooms.length > 0;
  for (const room of rooms) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "room-item" + (room.name === activeRoom ? " active" : "");
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = room.name;
    const meta = document.createElement("span");
    meta.className = "meta";
    meta.textContent = `${room.online_count} 在线`;
    button.appendChild(name);
    button.appendChild(meta);
    button.addEventListener("click", () => {
      roomNameInput.value = room.name;
      connectRoom();
    });
    roomList.appendChild(button);
  }
}

async function refreshRooms() {
  try {
    const response = await fetch("/api/rooms");
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    renderRooms(data.rooms || []);
  } catch (_err) {
    // Keep last known room list on transient network errors.
  }
}

function connectRoom() {
  const room = roomNameInput.value.trim();
  if (!room) {
    statusText.textContent = "请先填写房间名";
    return;
  }
  if (
    room === activeRoom &&
    socket &&
    socket.readyState === WebSocket.OPEN
  ) {
    statusText.textContent = "已在该房间";
    return;
  }
  activeRoom = room;
  activeRoomTitle.textContent = room;
  if (socket) {
    socket.close();
  }
  const wsScheme = window.location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(
    `${wsScheme}://${window.location.host}/ws?room=${encodeURIComponent(room)}&user=guest`
  );
  socket.onopen = () => {
    statusText.textContent = `已连接 · ${room}`;
    refreshRooms();
  };
  socket.onmessage = (evt) => {
    let data;
    try {
      data = JSON.parse(evt.data);
    } catch (_err) {
      return;
    }
    handleSocketEvent(data);
  };
  socket.onclose = () => {
    statusText.textContent = "未连接";
    if (activeRoomTitle.textContent === room) {
      onlineCount.textContent = "0";
      memberList.innerHTML = "";
      currentMembers = [];
      hideMentionPopup();
    }
    refreshRooms();
  };
}

function handleSocketEvent(data) {
  if (data.type === "join_ack") {
    activeUser = data.payload.user;
    appendLine(`你是 ${activeUser}`, "system");
    renderPresence(data.payload.presence);
    refreshRooms();
    return;
  }
  if (data.type === "history") {
    messageList.innerHTML = "";
    for (const msg of data.payload.messages) {
      appendChatMessage(msg.user, msg.content);
    }
    return;
  }
  if (data.type === "new_message") {
    appendChatMessage(data.payload.user, data.payload.content);
    if (data.payload.user !== activeUser) {
      startTitleFlash();
    }
    return;
  }
  if (data.type === "message_rejected") {
    appendLine(`消息被拒绝：${data.payload.reason}`, "rejected");
    return;
  }
  if (data.type === "error") {
    appendLine(`错误：${data.payload.reason}`, "error");
    return;
  }
  if (data.type === "user_joined") {
    appendLine(`${data.payload.user} 加入了房间`, "system");
    refreshRooms();
    return;
  }
  if (data.type === "user_left") {
    appendLine(`${data.payload.user} 离开了房间`, "system");
    refreshRooms();
    return;
  }
  if (data.type === "presence") {
    renderPresence(data.payload);
    refreshRooms();
    return;
  }
  if (data.type === "announcement") {
    const payload = data.payload;
    if (payload && typeof payload === "object" && typeof payload.text === "string") {
      enqueueAnnouncement(payload.text);
    }
    return;
  }
  if (data.type === "react_rejected") {
    const payload = data.payload;
    if (payload && typeof payload === "object" && typeof payload.reason === "string") {
      appendLine(`互动被拒绝：${payload.reason}`, "rejected");
    }
    return;
  }
}

function sendMessage() {
  const content = messageInput.value.trim();
  if (!socket || socket.readyState !== WebSocket.OPEN || !content) {
    return;
  }
  if (containsBannedWords(content)) {
    appendLine("消息被拒绝：contains_banned_words", "rejected");
    return;
  }
  const mentionMatches = content.match(/@Guest-[A-Za-z0-9]{4}/g) || [];
  const mentions = mentionMatches.map((m) => m.slice(1));
  const payload = {
    type: "send_message",
    payload: {
      room: activeRoom,
      user: activeUser,
      content,
      mentions,
      client_msg_id: crypto.randomUUID(),
    },
  };
  socket.send(JSON.stringify(payload));
  messageInput.value = "";
  hideMentionPopup();
}

if (skinSelect) {
  skinSelect.addEventListener("change", () => {
    applySkin(skinSelect.value);
  });
}
applySkin(loadStoredSkin());

joinButton.addEventListener("click", connectRoom);
sendButton.addEventListener("click", sendMessage);
messageInput.addEventListener("input", () => {
  renderMentionCandidates();
});
messageInput.addEventListener("keydown", (evt) => {
  if (isMentionPopupOpen()) {
    if (evt.key === "ArrowDown") {
      evt.preventDefault();
      mentionIndex = (mentionIndex + 1) % mentionCandidates.length;
      showMentionPopup(mentionCandidates);
      return;
    }
    if (evt.key === "ArrowUp") {
      evt.preventDefault();
      mentionIndex =
        (mentionIndex - 1 + mentionCandidates.length) % mentionCandidates.length;
      showMentionPopup(mentionCandidates);
      return;
    }
    if (evt.key === "Escape") {
      evt.preventDefault();
      hideMentionPopup();
      return;
    }
    if (evt.key === "Enter" || evt.key === "Tab") {
      evt.preventDefault();
      acceptMentionSelection();
      return;
    }
  }
  if (evt.key === "Enter") {
    sendMessage();
  }
});
roomNameInput.addEventListener("keydown", (evt) => {
  if (evt.key === "Enter") {
    connectRoom();
  }
});

refreshRooms();
setInterval(refreshRooms, 3000);
loadBannedWords();
