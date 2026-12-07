const statusText = document.getElementById("status-text");
const roomNameInput = document.getElementById("room-name");
const joinButton = document.getElementById("join-button");
const messageList = document.getElementById("message-list");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");

let socket = null;
let activeRoom = "";
let activeUser = "";

function appendLine(text) {
  const li = document.createElement("li");
  li.textContent = text;
  messageList.appendChild(li);
  messageList.scrollTop = messageList.scrollHeight;
}

function connectRoom() {
  const room = roomNameInput.value.trim();
  if (!room) {
    statusText.textContent = "Room name required";
    return;
  }
  activeRoom = room;
  if (socket) {
    socket.close();
  }
  const wsScheme = window.location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(
    `${wsScheme}://${window.location.host}/ws?room=${encodeURIComponent(room)}&user=guest`
  );
  socket.onopen = () => {
    statusText.textContent = `Connected: ${room}`;
  };
  socket.onmessage = (evt) => {
    const data = JSON.parse(evt.data);
    if (data.type === "join_ack") {
      activeUser = data.payload.user;
      appendLine(`[system] you are ${activeUser}`);
      return;
    }
    if (data.type === "history") {
      messageList.innerHTML = "";
      for (const msg of data.payload.messages) {
        appendLine(`${msg.user}: ${msg.content}`);
      }
      return;
    }
    if (data.type === "new_message") {
      appendLine(`${data.payload.user}: ${data.payload.content}`);
      return;
    }
    if (data.type === "message_rejected") {
      appendLine(`[system] rejected: ${data.payload.reason}`);
      return;
    }
    if (data.type === "error") {
      appendLine(`[system] error: ${data.payload.reason}`);
      return;
    }
    if (data.type === "user_joined") {
      appendLine(`[system] ${data.payload.user} joined`);
      return;
    }
    if (data.type === "user_left") {
      appendLine(`[system] ${data.payload.user} left`);
    }
  };
  socket.onclose = () => {
    statusText.textContent = "Disconnected";
  };
}

function sendMessage() {
  const content = messageInput.value.trim();
  if (!socket || socket.readyState !== WebSocket.OPEN || !content) {
    return;
  }
  const payload = {
    type: "send_message",
    payload: {
      room: activeRoom,
      user: activeUser,
      content,
      client_msg_id: crypto.randomUUID(),
    },
  };
  socket.send(JSON.stringify(payload));
  messageInput.value = "";
}

joinButton.addEventListener("click", connectRoom);
sendButton.addEventListener("click", sendMessage);
messageInput.addEventListener("keydown", (evt) => {
  if (evt.key === "Enter") {
    sendMessage();
  }
});