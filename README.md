# Identity-Verified Multiplayer Arena — Tic-Tac-Toe

A real-time multiplayer Tic-Tac-Toe platform for IIIT‑H students where **face recognition replaces passwords**. Players log in via webcam, challenge each other in a live lobby, and compete on a shared board with Elo ratings that update instantly after every match.

---

## **Prerequisites**

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- Working webcam for login

---

## **Environment Configuration**

Create a `.env` file in the project root with these values:

```env
MONGO_HOST="mongodb://mongo:27017/"
MYSQL_HOST="mysql"
MYSQL_USER=
MYSQL_USER_PASSWORD=
MYSQL_ROOT_PASSWORD=first_time_docker_sql
MYSQL_PORT=3306

REDIS_HOST="redis"
```

> **Note:** `MONGO_HOST`, `MYSQL_HOST`, and `REDIS_HOST` are set to match the Docker Compose setup. If `MYSQL_USER` is blank, the app falls back to `root`. If `MYSQL_USER_PASSWORD` is blank, it falls back to `MYSQL_ROOT_PASSWORD`.

## **Database Initialization**

Start the Docker containers first, then run the seeder once from within the backend container. It creates both databases and tables, then populates them by fetching profile photos from each student's IIIT web page.

```bash
docker exec -it tic_tac_toe_project_backend bash -c "cd script && python scrapImages_and_populateDB.py"
```

> **Warning:** Re-running this script resets **all** Elo ratings to `1200` and sets all players offline. Only run it to start fresh.

The script reads `batch_data.csv`, which contains `uid`, `name`, and `website_url` columns.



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

### **3. Open the app**

Go to `http://localhost:8000` in a browser with webcam access.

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
         ├── MongoDB (tic_tac_toe_iiith) — profile images for face recognition
         └── Redis                       — game state, cached face encodings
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
├── docker-compose.yml    # Multi-container orchestration (backend + MySQL + MongoDB + Redis)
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
    ├── services/         # Centralized database and caching services
    │   ├── dbService.py
    │   └── redisService.py
    ├── script/           # Database migrations and tools
    │   ├── batch_data.csv
    │   ├── scrapImages_and_populateDB.py
    │   └── update_rating.py
    └── utils/            # Helper scripts and face match models
        └── facial_recognition_module.py
```

---

## **Containerization**

The project is fully containerized using **Docker** and **Docker Compose**. A single `docker-compose up` command spins up the entire stack — no need to install Python, databases, or native build tools on your host machine.

| Container | Image | Purpose |
|---|---|---|
| `tic_tac_toe_project_backend` | Built from `Dockerfile` (`python:3.13-slim`) | FastAPI server + face recognition |
| `tic_tac_toe_project_mysql` | `mysql:8.4` | Player data & Elo ratings |
| `tic_tac_toe_project_mongo` | `mongo:8` | Profile images for face matching |
| `tic_tac_toe_project_redis` | `redis:8.0.0` | Centralized game state & cache |

- The `Dockerfile` installs `build-essential`, `cmake`, `gcc`, and `g++` inside the container to compile `dlib`/`face-recognition`, so your host machine doesn't need any C++ toolchain.
- Database volumes (`mongo_data`, `sql_data`) are persisted across container restarts.
- Environment variables are injected at runtime via `env_file` — secrets are **never baked into the image** (`.env` is excluded by `.dockerignore`).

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

## **Scaling Challenges & Optimizations**

### 1. Overcoming the Async Event-Loop Bottleneck
**The Problem:** During load testing with 1,000 simulated concurrent users, the application began dropping active WebSocket connections. Profiling revealed that the `dlib` facial recognition encoding was highly CPU-bound. Because the `/login` endpoint was initially defined as an `async def` function, the heavy math operations were executing on the main Python thread. This starved FastAPI's asynchronous event loop, blocking it from maintaining active WebSockets or accepting new connections until the calculations finished.

**The Solution:** 
I refactored the login logic from an `async def` to a standard synchronous `def` function. In FastAPI, this simple change automatically pushes the blocking CPU work into Starlette's background thread pool. As a result, heavy facial recognition tasks are executed concurrently across multiple threads/CPU cores, leaving the main event loop 100% free to manage thousands of active real-time WebSockets without lag.

### 2. Thread Pool Exhaustion & The Need for Message Queues
**The Limitation:** While the thread pool successfully handles dozens of users, simulating 1,000 simultaneous logins revealed a hard architectural limit. FastAPI's underlying `AnyIO` thread pool defaults to 40 threads. When 1,000 concurrent heavy facial-recognition tasks arrive, 40 grab threads and begin utilizing the 24 physical CPU cores, while the remaining 960 queue up internally. This causes the server to exhaust OS file descriptors (sockets) holding the pending connections, ultimately resulting in the OS forcefully dropping the connections (`RemoteDisconnected`) before the code even executes.

**Proposed Solution (Next Steps):**
To scale to thousands of simultaneous users without dropping connections, the monolithic architecture must be decoupled. The proposed solution is to implement a **Message Queue** (e.g., Redis + Celery/ARQ). Instead of processing the heavy C++ `dlib` math on the web server's thread pool, FastAPI would instantly offload the images into the queue and immediately return a status. A separate pool of background worker nodes (scaled to match the 24 physical CPU cores) would consume the queue efficiently, completely preventing connection drops and maximizing CPU utilization without starving the web server.

---

## **Fault Tolerance & Architectural Resilience**

To elevate the application from a standard web project to a robust, AAA-style competitive game engine, several major fault-tolerance mechanics were engineered:

### 1. Decoupled State Management
In-memory connection objects (WebSockets) were completely decoupled from persistent game states (Redis). If a player loses their internet connection, their WebSocket safely drops, but their game remains alive in the database. When they reconnect, the server simply bridges their new connection to the existing Redis state and physically redraws the exact X and O DOM elements on their screen mid-game.

### 2. The "Zombie Hunter" Protocol
When deploying to volatile containerized environments, entire server processes can unexpectedly crash. To prevent "Zombie" rooms (permanently abandoned games cluttering the database), a background asynchronous task was injected into FastAPI's startup lifecycle. This "Zombie Hunter" pauses for a 40-second grace period on boot to allow legitimate players to reconnect. It then sweeps the Redis database, identifies any games that failed to recover, and safely deletes them while recording a mathematical draw (`0.5` Elo calculation) so neither player is unfairly penalized for the server failure.

### 3. Independent Lifecycle Tracking
When handling complex state transitions (like both players dropping simultaneously, but only one reconnecting), single-variable tracking causes race conditions. To solve the "Overridden Status Bug", Player X and Player O's connection lifecycles were entirely separated in Redis. The server independently tracks `status_x` and `status_o`, ensuring that Player A's forfeit timer continues ticking even if Player B successfully reconnects to the match.

### 4. Input Validation Security (Payload Fuzzing Defenses)
Because the application relies heavily on real-time WebSockets, it is vulnerable to malicious users injecting garbage JSON directly via the browser console. The `receive_json` event loop was fortified with strict mathematical bounds checking and `try/except` safeguards, guaranteeing that a maliciously forged `{"index": "HACK"}` payload immediately returns an error rather than throwing a `ValueError` and crashing the asynchronous task.
