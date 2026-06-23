import csv
import os

import pymysql
import requests
from dotenv import load_dotenv
from pymongo import MongoClient
from src.utils.facial_recognition_module import get_face_encoding

load_dotenv()

mongoDBLink = os.getenv("MONGO_HOST")
client = MongoClient(mongoDBLink)
database = client["tic_tac_toe_iiith"]
profiles = database["profiles"]


connect = pymysql.connect(
    host=os.getenv("MYSQL_HOST"),
    user=os.getenv("MYSQL_USER") or "root",
    password=os.getenv("MYSQL_USER_PASSWORD") or os.getenv("MYSQL_ROOT_PASSWORD"),
    port=int(os.getenv("MYSQL_PORT") or 3306),
)

cursor = connect.cursor()
cursor.execute("create database if not exists tic_tac_toe_iiith")
cursor.execute("USE tic_tac_toe_iiith")

cursor.execute(
    "CREATE TABLE IF NOT EXISTS players ("
    "  uid VARCHAR(50) PRIMARY KEY,"
    "  name VARCHAR(50) DEFAULT NULL,"
    "  elo_rating INT DEFAULT 1200,"
    "  is_online BOOLEAN DEFAULT FALSE"
    ")"
)
connect.commit()
cursor.execute("""create table if not exists games (
    game_id INT AUTO_INCREMENT PRIMARY KEY,
    player1_id VARCHAR(50),
    player2_id VARCHAR(50),
    board_state VARCHAR(9) DEFAULT "_________",
    current_turn VARCHAR(50),
    status VARCHAR(20) DEFAULT "waiting",
    FOREIGN KEY (player1_id) REFERENCES players(uid),
    FOREIGN KEY (player2_id) REFERENCES players(uid)
)""")
connect.commit()

# Re-running this script resets all player ratings to default ELO and sets all players offline.
cursor.execute("UPDATE players SET is_online = 0")
cursor.execute("UPDATE players SET elo_rating = 1200")
connect.commit()

with open("batch_data.csv") as file:
    data = csv.DictReader(file)
    for row in data:
        uid = row["uid"]
        
        if profiles.find_one({"uid": uid, "face_encoding": {"$exists": True}}):
            print(f"Skipping {uid} - Face encoding already exists in DB")
            continue

        url = "http://" + row["website_url"] + "/images/pfp.jpg"
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                cursor.execute(
                    "insert ignore into players(uid,name) values (%s,%s)", (uid, row["name"])
                )
                connect.commit()
                image_data = response.content
                encoding = get_face_encoding(image_data)
                
                if encoding is not None:
                    face_encoding = encoding.tolist()
                    # Only store the uid and face_encoding (no images!)
                    doc = {"uid": uid, "face_encoding": face_encoding}
                    profiles.update_one({"uid": uid}, {"$set": doc}, upsert=True)
                    print(f"Record for the student with id {uid} is successfully created")
                else:
                    print(f"Skipped {uid}: No face detected in the image")
            else:
                print(f"Failed to fetch data for {uid}. Status: {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"skipping {row['uid']} - Connection timed outz")
            continue
connect.close()
client.close()
