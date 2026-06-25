// i need to do something for room id.
const roomId = sessionStorage.getItem("current_game_id") || "test_room";
const protocol = window.location.protocol === "https:" ? "wss" : "ws";

let ws = null;
let reconnectInterval = null;
let reconnectAttempts = 0;

function connectWebSocket() {
    ws = new WebSocket(`${protocol}://${window.location.host}/ws/room/${roomId}`);

    ws.onopen = () => {
        console.log("Connected to room");
        if (reconnectInterval) {
            clearInterval(reconnectInterval);
            reconnectInterval = null;
            reconnectAttempts = 0;
            console.log("Reconnected successfully!");
        }
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log("Received : ", data);

        switch(data.type) {
            case "init":
                console.log("My assigned symbol:", data.symbol);
                if (reconnectAttempts === 0) {
                    UI.alert(data.message);
                }
                break;
            case "board_state":
                const boardArray = data.board.split("");
                boardArray.forEach((symbol, idx) => {
                    if (symbol !== "_") {
                        let cell = document.querySelector(`[data-index="${idx}"]`);
                        cell.innerText = symbol;
                        cell.style.color = symbol === "X" ? "var(--x-color)" : "var(--o-color)";
                        cell.setAttribute('data-index', '-1');
                        cell.style.pointerEvents = "none";
                    }
                });
                break;
            case "start":
                console.log("Game started , Turn : ", data.your_turn);
                break;
            case "move":
                let cell = document.querySelector(`[data-index="${data.index}"]`);
                cell.innerText = data.symbol;
                cell.style.color = data.symbol === "X" ? "var(--x-color)" : "var(--o-color)";
                cell.setAttribute('data-index', '-1');
                cell.style.pointerEvents = "none";
                break;
            case "result":
                setTimeout(() => {
                    UI.toast(data.status == "win" ? `Player ${data.winner} won!\n\nReturning to lobby in 3 seconds...` : "It's a draw!\n\nReturning to lobby in 3 seconds...").then(() => {
                        window.location.href = "lobby.html";
                    });
                }, 100);
                break;
            case "error":
                UI.alert("oops : " + data.message);
                break;
            case "system_alert":
                UI.toast(data.message);
                break;
            case "system":
                UI.toast(data.message).then(() => {
                    window.location.href = "lobby.html";
                });
                break;
        }
    };

    ws.onclose = (event) => {
        console.log("WebSocket disconnected. Attempting to reconnect...");
        if (!reconnectInterval) {
            reconnectAttempts = 0;
            reconnectInterval = setInterval(() => {
                reconnectAttempts++;
                if (reconnectAttempts > 30) {
                    clearInterval(reconnectInterval);
                    UI.alert("Failed to reconnect after 30 seconds. You have forfeited the match.");
                    window.location.href = "lobby.html";
                    return;
                }
                
                UI.toast(`Reconnection attempt ${reconnectAttempts}/10...`, 1000);
                connectWebSocket();
            }, 1000);
        }
    };
}

function makeMove(cellIndex){
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    const moveData = {
        type: "move",
        index: cellIndex
    }
    ws.send(JSON.stringify(moveData))
}

// Initial connection
connectWebSocket();

document.querySelectorAll(".cell").forEach(cell =>{
    cell.addEventListener('click',()=>{
        const index = Number(cell.getAttribute('data-index'));
        console.log("attemt of move at index :" , index)
        if(index != -1) makeMove(Number(index)); 
    })
})