import os

import pymysql
from dotenv import load_dotenv
from fastapi import APIRouter, File, Request, UploadFile
from pymongo import MongoClient

from utils import facial_recognition_module

load_dotenv()
login_router = APIRouter()

# Global variable to cache the precomputed encodings
ENCODINGS_CACHE = None


def get_encodings_cache():
    """Lazily initialize the face encodings exactly once."""
    global ENCODINGS_CACHE
    if ENCODINGS_CACHE is None:
        print("Building face encodings cache...")
        client = MongoClient(os.getenv("MONGO_HOST"))
        db = client["tic_tac_toe_iiith"]

        # 1. Load faces from MongoDB
        profileDict = {}
        for doc in db["profiles"].find():
            profileDict[doc["uid"]] = doc["image"]

        # 2. Generate the encodings once
        ENCODINGS_CACHE = facial_recognition_module.build_encodings_cache(profileDict)
        client.close()

    return ENCODINGS_CACHE


@login_router.post("/login")
async def get_image(request: Request, image: UploadFile = File(...)):
    image_data = await image.read()

    # Load the encodings cache (does the heavy lifting only on the first request)
    encodings_cache = get_encodings_cache()

    connection = pymysql.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER") or "root",
        password=os.getenv("MYSQL_USER_PASSWORD") or os.getenv("MYSQL_ROOT_PASSWORD"),
        port=int(os.getenv("MYSQL_PORT") or 3306),
    )
    cursor = connection.cursor()

    cursor.execute("USE tic_tac_toe_iiith")

    # Use the precomputed cache instead of building it every time
    closestMatch = facial_recognition_module.find_closest_match(image_data, encodings_cache)

    if closestMatch:
        cursor.execute("SELECT name FROM players WHERE uid = %s", (closestMatch,))
        result = cursor.fetchone()
        student_name = result[0] if result else "Unknown Student"

        # Mark them as online
        cursor.execute("UPDATE players SET is_online = 1 WHERE uid=%s", (closestMatch,))
        connection.commit()
        connection.close()

        # Set the server-side session — sends a signed cookie to the browser
        request.session["uid"] = closestMatch
        request.session["name"] = student_name

        # SUCCESS: This is what the JavaScript 'fetch' is waiting for
        return {"status": "success", "uid": closestMatch, "name": student_name}

    else:
        connection.close()
        # FAILURE: Tell the browser it failed
        return {"status": "failure", "message": "Face not recognized"}
