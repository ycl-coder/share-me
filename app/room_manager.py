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

    def active_rooms(self) -> list[str]:
        return sorted(self._room_connections.keys())