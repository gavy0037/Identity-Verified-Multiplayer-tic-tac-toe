# Identity-Verified Multiplayer Arena — Tic-Tac-Toe

A real-time multiplayer Tic-Tac-Toe platform for IIIT‑H students where **face recognition replaces passwords**. Players log in via webcam, challenge each other in a live lobby, and compete on a shared board with Elo ratings that update instantly after every match.

---

## **Architecture Overview**

```text
Browser (frontend/login.html)
    │  POST /login  (webcam snapshot)
    ▼
FastAPI (src/main.py)
    ├── /login          → face recognition → signed session cookie
    ├── /ws/lobby       → WebSocket: presence, challenges, leaderboard
    └── /ws/room/{id}   → WebSocket: game moves, win/draw, rating updates
         │
         ├── MySQL (tic_tac_toe_iiith)   — players, elo ratings, online status
         └── MongoDB (tic_tac_toe_iiith) — profile images for face recognition
```

**User flow:** `login.html` → face capture → lobby (player list + leaderboard) → challenge/accept → game board → rating update → lobby leaderboard refreshes.

---

## **Directory Structure**

```text
.
├── .env                  # Local environment configuration
├── .gitignore            # Git ignore rules
├── .python-version       # Python version pin
├── pyproject.toml        # Professional UV dependencies & tools (Ruff)
├── uv.lock               # Dependency lockfile
├── README.md             # Project documentation
├── frontend/             # SPA Web Client
│   ├── login.html        # Webcam login screen (face recognition)
│   ├── lobby.html        # Matchmaking lobby & Leaderboard
│   ├── game.html         # Multiplayer game arena
│   ├── style.css         # Modern visual stylesheet
│   ├── script.js         # Webcam login handler
│   ├── lobby.js          # Challenge broker via WebSockets
│   ├── game.js           # Turn-by-turn game controller
│   ├── ui.js             # General UI elements/utilities
│   └── tictactoe.png     # Application cover asset
└── src/                  # FastAPI Web Server Source
    ├── main.py           # App bootstrap, middleware, and mountpoints
    ├── api/              # API controllers & WebSocket routers
    │   ├── challenge_endpoint.py
    │   ├── lobby_endpoint.py
    │   └── login_endpoint.py
    ├── manager/          # Connection state management
    │   ├── lobby_manager.py
    │   └── room_manager.py
    ├── script/           # Database migrations and tools
    │   ├── batch_data.csv
    │   ├── scrapImages_and_populateDB.py
    │   └── update_rating.py
    └── utils/            # Helper scripts and face match models
        └── facial_recognition_module.py
```

---

## **Prerequisites**

- Python `>= 3.13`
- `uv` package manager
- MySQL `8+`
- MongoDB (local or Atlas)
- Working webcam for login
- CMake + C++ compiler (required to build `dlib` / `face-recognition`)

---

## **Environment Configuration**

Create a `.env` file in the project root with these values:

```env
MONGO_HOST=
MYSQL_HOST=
MYSQL_USER=
MYSQL_USER_PASSWORD=
MYSQL_ROOT_PASSWORD=
MYSQL_PORT=
```

> **Note:** If `MYSQL_USER` is blank, the app falls back to `root`. If `MYSQL_USER_PASSWORD` is blank, it falls back to `MYSQL_ROOT_PASSWORD`.

---

## **Database Schemas**

### **MySQL — `tic_tac_toe_iiith`**

The seeder creates the table automatically on first run.

#### **`players`**

| Column       | Type               | Default | Notes                             |
|--------------|--------------------|---------|-----------------------------------|
| `uid`        | `VARCHAR(50) PK`   | —       | Student UID from `batch_data.csv` |
| `name`       | `VARCHAR(50)`      | `NULL`  | Student display name              |
| `elo_rating` | `INT`              | `1200`  | Standard Elo starting rating      |
| `is_online`  | `BOOLEAN`          | `false` | Set on WS connect/disconnect      |

### **MongoDB — `tic_tac_toe_iiith`**

#### **Collection: `profiles`**

| Field   | Type     | Notes                                         |
|---------|----------|-----------------------------------------------|
| `uid`   | `String` | Matches MySQL `players.uid`                   |
| `image` | `Binary` | Raw JPEG bytes of the student's profile photo |

---

## **Database Initialization**

Run the seeder once from the `src/script/` directory. It creates both databases and tables, then populates them by fetching profile photos from each student's IIIT web page.

```bash
# From the project root
cd src/script
python scrapImages_and_populateDB.py
```

> **Warning:** Re-running this script resets **all** Elo ratings to `1200` and sets all players offline. Only run it to start fresh.

The script reads `src/script/batch_data.csv`, which contains `uid`, `name`, and `website_url` columns.

---

## **Starting the Server**

### **1. Install dependencies**

```bash
uv sync
```

### **2. Run the FastAPI server**

```bash
cd src
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The server:
- Serves static frontend files from `frontend/`
- Handles the REST login endpoint at `POST /login`
- Handles the lobby WebSocket at `ws://localhost:8000/ws/lobby`
- Handles game WebSockets at `ws://localhost:8000/ws/room/{room_id}`

> **HTTPS / ngrok note:** Session cookies are set with `SameSite=None; Secure`, so HTTPS is required. For local development without TLS, use `ngrok` or temporarily change `https_only=True` to `False` in `src/main.py`.

### **3. Open the app**

Go to `http://localhost:8000` or your `ngrok` URL in a browser with webcam access.

---

## **API & WebSocket Reference**

### **`POST /login`**

Request:
- multipart form data with key `image`

Success response example:

```json
{
  "status": "success",
  "uid": "2023xyz",
  "name": "Student Name"
}
```

Failure response example:

```json
{
  "status": "failure",
  "message": "Face not recognized"
}
```

On success, the app sets a signed `SessionMiddleware` cookie. All WebSocket connections use that cookie for authentication.

### **`WS /ws/lobby`**

Send JSON messages:

| `type`               | Fields                                | Effect                                                        |
|----------------------|---------------------------------------|---------------------------------------------------------------|
| `join`               | —                                     | Mark player online and broadcast lobby state                  |
| `challenge_request`  | `to_player`, `from_player`            | Deliver a challenge notification                              |
| `challenge_response` | `to_player`, `from_player`, `accepted` | Start the game or notify rejection                            |

Received events include: `player_list`, `leaderboard`, `incoming_challenge`, `game_start`, `challenge_rejected`.

### **`WS /ws/room/{room_id}`**

The lobby generates `room_id` as `game_{challenger_uid}_{responder_uid}`.

| `type`  | Fields   | Effect                                                   |
|---------|----------|----------------------------------------------------------|
| `move`  | `index`  | Place symbol on board cell `0–8` and broadcast game state |

Received events include: `init`, `start`, `move`, `result`, `error`, `system`.

---

## **Elo Rating System**

Ratings update automatically after every game using the standard Elo formula with `K=32`:

```text
win  → result = 1.0
draw → result = 0.5
lose → result = 0.0
```

Ratings are recalculated and saved to MySQL immediately, then the lobby leaderboard is pushed live via WebSocket.

---

## **Assumptions**

1. **Face recognition is a black box.** `src/utils/facial_recognition_module.py` is provided and should not be modified. The app calls `build_encodings_cache()` once at first login and reuses it.
2. **Student profile images are accessible** at `http://<website_url>/images/pfp.jpg`.
3. **Single-process authority.** `ConnectionManager` and `room_manager` are in-memory, so horizontal scaling is not supported.
4. **HTTPS is required for session cookies.** The server should run behind TLS or use an `ngrok` tunnel for local testing.
5. **UIDs must match across MySQL and MongoDB.** The seeder uses `INSERT IGNORE` so re-running it won’t duplicate rows.
6. **Python ≥ 3.13 is required.** `pyproject.toml` enforces this, and `dlib` may need CMake plus a C++ compiler to build.
