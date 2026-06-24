from fastapi import WebSocket

class room_manager:
    def __init__(self):
        self.room_connections: dict[str, dict[str, WebSocket]] = {} # room_id -> {uid: socket}

    async def connect(self, websocket: WebSocket, room_id: str, uid: str):
        if room_id not in self.room_connections:
            self.room_connections[room_id] = {}

        await websocket.accept()

        if len(self.room_connections[room_id]) >= 2:
            await websocket.close(code=1008, reason="room_full")
            return False

        self.room_connections[room_id][uid] = websocket
        return True

    async def disconnect(self, websocket: WebSocket, room_id: str, uid: str):
        if room_id in self.room_connections:
            curr_room = self.room_connections[room_id]
            if uid in curr_room:
                del curr_room[uid]

            if len(curr_room) == 0:
                del self.room_connections[room_id]
            else:
                for rem_uid, remaining in curr_room.items():
                    await remaining.send_json(
                        {"type": "system", "message": "Opponent disconnected. Returning to lobby..."}
                    )
                del self.room_connections[room_id]

    async def broadcast(self, data: dict, room_id: str, sender: WebSocket = None):
        if room_id in self.room_connections:
            for uid, opponent in self.room_connections[room_id].items():
                if opponent != sender:
                    await opponent.send_json(data)

room_connection_manager = room_manager()

def check_win_or_draw(board: str, symbol: str) -> int:
    filled_cells = 0
    count_in_main_diagonal = 0
    count_in_other_diagonal = 0
    for i in range(0, 3):
        count_in_row = 0
        count_in_col = 0
        for j in range(0, 3):
            idx = i * 3 + j
            col_idx = j * 3 + i
            if board[idx] != "_":
                filled_cells += 1
            if board[idx] == symbol:
                count_in_row += 1
            if board[col_idx] == symbol:
                count_in_col += 1
            if j == i and board[idx] == symbol:
                count_in_main_diagonal += 1
            if j + i == 2 and board[idx] == symbol:
                count_in_other_diagonal += 1
        if count_in_row == 3 or count_in_col == 3:
            return 1
    if count_in_main_diagonal == 3 or count_in_other_diagonal == 3:
        return 1

    # In 9 checks, filled_cells will actually be 9 if board is full (Wait! 
    # my loop is counting each cell 3 times because it's inside double loop...
    # Actually wait, `idx = i * 3 + j` covers all 9 exactly once!
    # Ah, let's verify. Yes, 3x3 loop, `idx` is 0 to 8 once. So filled_cells counts correctly.
    if filled_cells == 9:
        return 2

    return 0
