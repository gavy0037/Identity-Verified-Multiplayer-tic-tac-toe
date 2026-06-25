import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.api.lobby_endpoint import get_leaderboard
from src.manager.lobby_manager import manager as lobby_manager
from src.manager.room_manager import check_win_or_draw, room_connection_manager
from src.services.dbService import get_mysql_connection
from src.services.redisService import redis_service

game_router = APIRouter()

def update_rating(result: float, self_uid: str, opponent_uid: str):
    """
    result :
    1-> win , 0.5 -> draw , 0 -> lose
    """

    connect = get_mysql_connection()
    cursor = connect.cursor()

    cursor.execute("SELECT elo_rating FROM players WHERE uid=%s", (self_uid))
    self_rating_row = cursor.fetchone()
    self_rating = self_rating_row[0] if self_rating_row else 1200

    cursor.execute("SELECT elo_rating FROM players WHERE uid=%s", (opponent_uid))
    opponent_rating_row = cursor.fetchone()
    opponent_rating = opponent_rating_row[0] if opponent_rating_row else 1200

    self_win_probabilty = 1 / (1 + 10 ** ((opponent_rating - self_rating) / 400))
    self_newRating = round(
        self_rating + 32 * (result - self_win_probabilty)
    )  

    opponent_win_probability = 1 / (1 + 10 ** ((self_rating - opponent_rating) / 400))
    opponent_newRating = round(opponent_rating + 32 * ((1 - result) - opponent_win_probability))

    cursor.execute("UPDATE players SET elo_rating=%s WHERE uid=%s", (str(self_newRating), self_uid))
    cursor.execute(
        "UPDATE players SET elo_rating=%s WHERE uid=%s", (str(opponent_newRating), opponent_uid)
    )
    connect.commit()
    connect.close()


async def check_win(websocket: WebSocket, symbol: str, room_id: str, self_uid: str):
    room_data = redis_service.get_room(room_id)
    if not room_data:
        return
    board = room_data['board']
    result = check_win_or_draw(board, symbol)
    
    if result == 1:
        redis_service.update_room(room_id, board, room_data['turn'], game_over='1')
        await room_connection_manager.broadcast({"type": "result", "status": "win", "winner": symbol}, room_id)

        opp_uid = room_data['player_o'] if symbol == 'X' else room_data['player_x']
        update_rating(1.0, self_uid, opp_uid)
        await lobby_manager.broadcast({"type": "leaderboard", "players": get_leaderboard()})

        redis_service.remove_room(room_id)

    elif result == 2:
        redis_service.update_room(room_id, board, room_data['turn'], game_over='1')
        await room_connection_manager.broadcast({"type": "result", "status": "draw", "winner": None}, room_id)

        opp_uid = room_data['player_o'] if symbol == 'X' else room_data['player_x']
        update_rating(0.5, self_uid, opp_uid)
        await lobby_manager.broadcast({"type": "leaderboard", "players": get_leaderboard()})

        redis_service.remove_room(room_id)


async def handle_forfeit(websocket: WebSocket, room_id: str, self_uid: str):
    room_data = redis_service.get_room(room_id)
    if not room_data:
        return

    if room_data.get('game_over') == '0':
        redis_service.update_room(room_id, room_data['board'], room_data['turn'], game_over='1')
        symbol = 'X' if room_data['player_x'] == self_uid else 'O'
        opp_uid = room_data['player_o'] if symbol == 'X' else room_data['player_x']

        if opp_uid:
            update_rating(0.0, self_uid, opp_uid)
            await lobby_manager.broadcast({"type": "leaderboard", "players": get_leaderboard()})

async def zombie_hunter_task():
    await asyncio.sleep(40)
    print("Zombie Hunter waking up to check for abandoned rooms...")
    rooms = redis_service.get_all_rooms()
    cleared = 0
    for room_id in rooms:
        room_data = redis_service.get_room(room_id)
        if room_data and room_data.get('game_over') == '0':
            # Check if nobody is connected in memory
            if room_id not in room_connection_manager.room_connections or len(room_connection_manager.room_connections[room_id]) == 0:
                print(f"Zombie Hunter found abandoned room {room_id}. Resolving as draw...")
                player_x = room_data.get('player_x')
                player_o = room_data.get('player_o')
                if player_x and player_o:
                    update_rating(0.5, player_x, player_o)
                
                redis_service.update_room(room_id, room_data.get('board', ''), room_data.get('turn', ''), game_over='1')
                redis_service.remove_room(room_id)
                cleared += 1
                
    if cleared > 0:
        await lobby_manager.broadcast({"type": "leaderboard", "players": get_leaderboard()})
    print(f"Zombie Hunter finished. Cleared {cleared} abandoned rooms.")


@game_router.websocket("/ws/room/{room_id}")
async def room_endpoint(room_id: str, websocket: WebSocket):
    user_uid = websocket.session.get("uid")
    if not user_uid:
        await websocket.accept()
        await websocket.close(code=1008, reason="Not authenticated")
        return

    room_data = redis_service.get_room(room_id)
    if not room_data:
        await websocket.accept()
        await websocket.close(code=1008, reason="Room does not exist")
        return

    success = await room_connection_manager.connect(websocket, room_id, user_uid)
    if not success:
        return

    symbol = 'X' if room_data['player_x'] == user_uid else 'O'
    await websocket.send_json({"type": "init", "symbol": symbol, "message": f"You are Player {symbol}"})
    await websocket.send_json({"type": "board_state", "board": room_data['board']})

    status_key = 'status_x' if symbol == 'X' else 'status_o'
    if room_data.get(status_key) == 'reconnecting':
        redis_service.update_player_status(room_id, symbol, 'playing')
        await room_connection_manager.broadcast({"type": "system_alert", "message": "Opponent reconnected! Game resuming."}, room_id, websocket)

    if len(room_connection_manager.room_connections[room_id]) == 2:
        for uid, conn in room_connection_manager.room_connections[room_id].items():
            conn_symbol = 'X' if room_data['player_x'] == uid else 'O'
            await conn.send_json({"type": "start", "your_turn": conn_symbol == room_data['turn']})

    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "move":
                try:
                    idx = int(data.get("index"))
                    if not (0 <= idx <= 8):
                        raise ValueError("Index out of bounds")
                except (ValueError, TypeError):
                    await websocket.send_json({"type": "error", "message": "Invalid move payload"})
                    continue
                
                room_data = redis_service.get_room(room_id)
                if not room_data:
                    break
                
                if room_data['turn'] != symbol:
                    await websocket.send_json({"type": "error", "message": "Not your turn"})
                    continue

                board = list(room_data['board'])
                if board[idx] != "_":
                    await websocket.send_json({"type": "error", "message": "Cell already occupied"})
                    continue

                if room_data['game_over'] == '1':
                    await websocket.send_json({"type": "error", "message": "Game is over"})
                    continue

                board[idx] = symbol
                new_board_str = "".join(board)
                new_turn = "O" if symbol == "X" else "X"

                redis_service.update_room(room_id, new_board_str, new_turn, room_data['game_over'])

                for uid, conn in room_connection_manager.room_connections[room_id].items():
                    conn_symbol = 'X' if room_data['player_x'] == uid else 'O'
                    await conn.send_json({
                        "type": "move",
                        "index": idx,
                        "symbol": symbol,
                        "your_turn": conn_symbol == new_turn,
                    })

                await check_win(websocket, symbol, room_id, user_uid)

    except WebSocketDisconnect:
        redis_service.update_player_status(room_id, symbol, 'reconnecting')
        await room_connection_manager.disconnect(websocket, room_id, user_uid)
        await room_connection_manager.broadcast({"type": "system_alert", "message": "Opponent disconnected! Waiting 10 seconds for reconnection..."}, room_id)
        
        await asyncio.sleep(10)
        
        if room_id in room_connection_manager.room_connections and user_uid in room_connection_manager.room_connections[room_id]:
            pass # User reconnected
        else:
            await handle_forfeit(websocket, room_id, user_uid)
            await room_connection_manager.broadcast({"type": "system", "message": "Opponent abandoned the match. You win! Returning to lobby..."}, room_id)
