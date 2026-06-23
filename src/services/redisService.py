import redis
import os
from pymongo import MongoClient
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
            client = MongoClient(os.getenv('MONGO_HOST'))
            db = client['tic_tac_toe_iiith']
            
            profile_dict = {}
            for doc in db['profiles'].find():
                profile_dict[doc['uid']] = doc['face_encoding']

            client.close()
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
            turn:'x'
            '''
        self.redis_server.hset(
            name=f'room:{room_id}',
            mapping={
                'player_o': player_o,
                'player_x': player_x,
                'board':'_________',
                'turn':'x'
            }
        )
    def remove_room(self , room_id: str):
        '''remove the room with the room id from redis'''
        self.redis_server.delete(f'room:{room_id}')
    def update_room(self , room_id: str , board: str , turn : str , status: str):
        '''update the specific room key with the new turn and board'''
        
        self.redis_server.hset(name=f'room:{room_id}' , key='board' , value=board)

        self.redis_server.hset(name=f'room:{room_id}', key='turn' , value=turn)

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