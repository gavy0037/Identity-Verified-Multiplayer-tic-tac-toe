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
├── .env                  # Environment variables (secrets, DB config)
├── .dockerignore         # Files excluded from Docker build context
├── .gitignore            # Git ignore rules
├── .python-version       # Python version pin
├── Dockerfile            # Container image for the FastAPI backend
├── docker-compose.yml    # Multi-container orchestration (backend + MySQL + MongoDB)
├── requirements.txt      # Python dependencies for Docker builds
├── pyproject.toml        # UV dependencies & tools (Ruff)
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

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- Working webcam for login

---

## **Environment Configuration**

Create a `.env` file in the project root with these values:

```env
MONGO_HOST=mongo
MYSQL_HOST=mysql
MYSQL_USER=
MYSQL_USER_PASSWORD=
MYSQL_ROOT_PASSWORD=
MYSQL_PORT=3306
```

> **Note:** `MONGO_HOST` and `MYSQL_HOST` are set to the Docker Compose service names (`mongo` and `mysql`) so containers can communicate over the internal Docker network. If `MYSQL_USER` is blank, the app falls back to `root`. If `MYSQL_USER_PASSWORD` is blank, it falls back to `MYSQL_ROOT_PASSWORD`.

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

Start the Docker containers first (see instructions below), then run the seeder once from within the backend container. It creates both databases and tables, then populates them by fetching profile photos from each student's IIIT web page.

```bash
docker exec -it tic_tac_toe_project_backend bash -c "cd script && python scrapImages_and_populateDB.py"
```

> **Warning:** Re-running this script resets **all** Elo ratings to `1200` and sets all players offline. Only run it to start fresh.

The script reads `src/script/batch_data.csv`, which contains `uid`, `name`, and `website_url` columns.

---

## **Containerization**

The project is fully containerized using **Docker** and **Docker Compose**. A single `docker-compose up` command spins up the entire stack — no need to install Python, databases, or native build tools on your host machine.

| Container | Image | Purpose |
|---|---|---|
| `tic_tac_toe_project_backend` | Built from `Dockerfile` (`python:3.13-slim`) | FastAPI server + face recognition |
| `tic_tac_toe_project_mysql` | `mysql:8.4` | Player data & Elo ratings |
| `tic_tac_toe_project_mongo` | `mongo:8` | Profile images for face matching |

- The `Dockerfile` installs `build-essential`, `cmake`, `gcc`, and `g++` inside the container to compile `dlib`/`face-recognition`, so your host machine doesn't need any C++ toolchain.
- Database volumes (`mongo_data`, `sql_data`) are persisted across container restarts.
- Environment variables are injected at runtime via `env_file` — secrets are **never baked into the image** (`.env` is excluded by `.dockerignore`).

---

## **Starting the Server**

### **1. Build and start all containers**

```bash
docker-compose up --build
```

To run in detached (background) mode:

```bash
docker-compose up --build -d
```

### **2. Stop the stack**

```bash
docker-compose down
```

To also remove persisted database volumes:

```bash
docker-compose down -v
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
5. **UIDs must match across MySQL and MongoDB.** The seeder uses `INSERT IGNORE` so re-running it won't duplicate rows.
6. **Docker handles all native dependencies.** The `Dockerfile` installs CMake and C++ compilers inside the container — no build tools needed on the host.
