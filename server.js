const http = require("http");
const fs = require("fs");
const path = require("path");
const WebSocket = require("ws");

const PORT = process.env.PORT || 3000;
const PUBLIC_DIR = __dirname;
const MAX_PLAYERS = 2;

const server = http.createServer((req, res) => {
  let urlPath = req.url === "/" ? "/index.html" : req.url;
  const filePath = path.join(PUBLIC_DIR, decodeURIComponent(urlPath.split("?")[0]));
  if (!filePath.startsWith(PUBLIC_DIR)) {
    res.writeHead(403);
    res.end();
    return;
  }
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404);
      res.end("Not found");
      return;
    }
    const ext = path.extname(filePath);
    const type =
      ext === ".html" ? "text/html" :
      ext === ".js" ? "text/javascript" :
      ext === ".png" ? "image/png" :
      "application/octet-stream";
    res.writeHead(200, { "Content-Type": type });
    res.end(data);
  });
});

const wss = new WebSocket.Server({ server });

const players = new Map(); // id -> { ws, x, y, character }
let nextId = 1;

function broadcast(obj, exceptId) {
  const msg = JSON.stringify(obj);
  for (const [id, p] of players) {
    if (id === exceptId) continue;
    if (p.ws.readyState === WebSocket.OPEN) p.ws.send(msg);
  }
}

function charactersState() {
  const out = { boy: null, girl: null };
  for (const [id, p] of players) {
    if (p.character) out[p.character] = id;
  }
  return out;
}

wss.on("connection", (ws) => {
  if (players.size >= MAX_PLAYERS) {
    ws.send(JSON.stringify({ type: "full" }));
    ws.close();
    return;
  }

  const id = nextId++;
  const state = { ws, x: 0, y: 400, character: null };
  players.set(id, state);

  ws.send(JSON.stringify({
    type: "welcome",
    id,
    players: Array.from(players.entries())
      .filter(([pid]) => pid !== id)
      .map(([pid, p]) => ({ id: pid, x: p.x, y: p.y, character: p.character })),
    characters: charactersState()
  }));

  broadcast({ type: "join", id, x: state.x, y: state.y, character: state.character }, id);

  ws.on("message", (raw) => {
    let msg;
    try { msg = JSON.parse(raw); } catch { return; }

    if (msg.type === "state" && typeof msg.x === "number") {
      state.x = msg.x; state.y = msg.y;
      state.facing = msg.facing; state.anim = msg.anim;
      broadcast({ type: "state", id, x: state.x, y: state.y, facing: state.facing, anim: state.anim }, id);
      return;
    }

    if (msg.type === "pick" && (msg.character === "boy" || msg.character === "girl")) {
      const taken = Array.from(players.values()).some(p => p.character === msg.character && p !== state);
      if (taken) {
        ws.send(JSON.stringify({ type: "pick_result", ok: false, character: msg.character }));
        return;
      }
      state.character = msg.character;
      broadcast({ type: "characters", characters: charactersState() }, null);
      return;
    }
  });

  ws.on("close", () => {
    players.delete(id);
    broadcast({ type: "leave", id });
    broadcast({ type: "characters", characters: charactersState() }, null);
  });
});

server.listen(PORT, () => console.log(`mini-parkour server listening on ${PORT}`));
