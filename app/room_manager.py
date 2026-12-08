from collections import defaultdict


class RoomManager:
    def __init__(self) -> None:
        self._room_connections: dict[str, dict[str, str]] = defaultdict(dict)

    def join(self, room: str, user: str, conn_id: str) -> list[str]:
        self._room_connections[room][conn_id] = user
        return self.members(room)

    def leave(self, room: str, conn_id: str) -> list[str]:
        room_map = self._room_connections.get(room, {})
        room_map.pop(conn_id, None)
        if not room_map and room in self._room_connections:
            self._room_connections.pop(room)
            return []
        return sorted(room_map.values())

    def members(self, room: str) -> list[str]:
        return sorted(self._room_connections.get(room, {}).values())

    def online_count(self, room: str) -> int:
        return len(self._room_connections.get(room, {}))

    def active_rooms(self) -> list[str]:
        return sorted(self._room_connections.keys())

    def summaries(self) -> list[dict]:
        result: list[dict] = []
        for room in self.active_rooms():
            members = self.members(room)
            result.append(
                {
                    "name": room,
                    "online_count": len(members),
                    "members": members,
                }
            )
        return result

    def presence(self, room: str) -> dict:
        members = self.members(room)
        return {
            "room": room,
            "online_count": len(members),
            "members": members,
        }

    def is_user_online(self, user: str) -> bool:
        for room_map in self._room_connections.values():
            if user in room_map.values():
                return True
        return False

    def normalize_mentions(self, room: str, mentions: list[str]) -> list[str]:
        online = set(self.members(room))
        result: list[str] = []
        seen: set[str] = set()
        for name in mentions:
            if name in online and name not in seen:
                seen.add(name)
                result.append(name)
        return result