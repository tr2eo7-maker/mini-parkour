const http = require("http");
const fs = require("fs");
const path = require("path");
const WebSocket = require("ws");

const PORT = process.env.PORT || 3000;
const PUBLIC_DIR = __dirname;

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
    const type = ext === ".html" ? "text/html" : ext === ".js" ? "text/javascript" : "application/octet-stream";
    res.writeHead(200, { "Content-Type": type });
    res.end(data);
  });
});

const wss = new WebSocket.Server({ server });

const players = new Map(); // id -> { ws, x, y, z, yaw, color }
const COLORS = [0xff6b6b, 0xffd93d, 0x6bcb77, 0xff9f45, 0xc780fa, 0x2ec4b6, 0xe76f51, 0xf24c9c];
let nextId = 1;

function broadcast(obj, exceptId) {
  const msg = JSON.stringify(obj);
  for (const [id, p] of players) {
    if (id === exceptId) continue;
    if (p.ws.readyState === WebSocket.OPEN) p.ws.send(msg);
  }
}

wss.on("connection", (ws) => {
  const id = nextId++;
  const color = COLORS[id % COLORS.length];
  const state = { ws, x: 0, y: 1.2, z: 0, yaw: 0, color };
  players.set(id, state);

  ws.send(JSON.stringify({
    type: "welcome",
    id,
    color,
    players: Array.from(players.entries())
      .filter(([pid]) => pid !== id)
      .map(([pid, p]) => ({ id: pid, x: p.x, y: p.y, z: p.z, yaw: p.yaw, color: p.color }))
  }));

  broadcast({ type: "join", id, color, x: state.x, y: state.y, z: state.z, yaw: state.yaw }, id);

  ws.on("message", (raw) => {
    let msg;
    try { msg = JSON.parse(raw); } catch { return; }
    if (msg.type === "state" && typeof msg.x === "number") {
      state.x = msg.x; state.y = msg.y; state.z = msg.z; state.yaw = msg.yaw || 0;
      broadcast({ type: "state", id, x: state.x, y: state.y, z: state.z, yaw: state.yaw }, id);
    }
  });

  ws.on("close", () => {
    players.delete(id);
    broadcast({ type: "leave", id });
  });
});

server.listen(PORT, () => console.log(`mini-parkour server listening on ${PORT}`));
