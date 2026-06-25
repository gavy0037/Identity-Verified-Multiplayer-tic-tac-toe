import redis
import os
from src.services.dbService import mongo_client
from src.utils import facial_recognition_module
import json
import numpy as np

class RedisService:
    def __init__(self):
        self.redis_server = redis.Redis(host=os.getenv('REDIS_HOST') , port=6379 , decode_responses=True)

    def ping(self):
        response = self.redis_server.ping()

        if response:
            print(response)
            
    def cache_face_encoding(self):
        # caches the users face encdoing on server startup
        print('Building face encoding cache...')
        if not self.redis_server.exists('face_encoding'):
            db = mongo_client['tic_tac_toe_iiith']
            
            profile_dict = {}
            for doc in db['profiles'].find():
                profile_dict[doc['uid']] = doc['face_encoding']

            self.redis_server.set('face_encoding' , json.dumps(profile_dict))
        print('face encoding cached')

    def get_face_encoding(self , ):
        if self.redis_server.exists('face_encoding'):
            raw = json.loads(self.redis_server.get('face_encoding'))
            return {uid: np.array(enc) for uid , enc in raw.items()}
        else:
            print('No face encoding cached !')
            return None

    def create_room(self , player_o : str , player_x: str , room_id: str):
        '''Create a key room:(room_id)
            Set value to a hash map object with deafault keys:
            player_o:
            player_x:
            board:[_]*9
            turn:'X'
            game_over: '0'
            '''
        self.redis_server.hset(
            name=f'room:{room_id}',
            mapping={
                'player_o': player_o,
                'player_x': player_x,
                'board':'_________',
                'turn':'X',
                'game_over': '0',
                'status_x': 'playing',
                'status_o': 'playing'
            }
        )
    def remove_room(self , room_id: str):
        '''remove the room with the room id from redis'''
        self.redis_server.delete(f'room:{room_id}')
        
    def update_player_status(self, room_id: str, symbol: str, status: str):
        '''Update the status of a specific player (e.g. playing, reconnecting)'''
        status_key = 'status_x' if symbol == 'X' else 'status_o'
        self.redis_server.hset(name=f'room:{room_id}', mapping={status_key: status})
    def update_room(self , room_id: str , board: str , turn : str , game_over: str = '0'):
        '''update the specific room key with the new turn, board and game_over status'''
        self.redis_server.hset(
            name=f'room:{room_id}',
            mapping={
                'board': board,
                'turn': turn,
                'game_over': game_over
            }
        )

    def get_room(self , room_id: str):
        room = self.redis_server.hgetall(name=f'room:{room_id}')
        return room
    def get_all_rooms(self):
        ''' Returns a list of room ids '''
        room_id_list = []

        for key in self.redis_server.scan_iter(match='room:*'):
            room_id_list.append(key[5:])
        return room_id_list

redis_service = RedisService()