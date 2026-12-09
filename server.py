import json
from typing import Dict
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

app = FastAPI()
rooms: Dict[str, Dict[str, WebSocket]] = {}

HTML_PAGE = """
<!DOCTYPE html>
<html lang="hu">
<head>
  <meta charset="UTF-8">
  <title>Meet MSN Reakciók</title>
  <style>
    body { font-family: sans-serif; background: #202124; color: white; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; margin: 0; overflow: hidden; }
    .card { background: #292a2d; padding: 20px; border-radius: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.4); text-align: center; width: 300px; z-index: 10; }
    input, select { width: 100%; padding: 10px; margin: 8px 0; border-radius: 8px; border: 1px solid #5f6368; background: #3c4043; color: white; box-sizing: border-box; font-size: 14px; }
    .btn-grid { display: flex; flex-direction: column; gap: 10px; margin-top: 15px; }
    button { padding: 12px; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; background: #8ab4f8; color: #202124; transition: 0.15s; }
    button:hover { background: #aecbfa; transform: scale(1.02); }
    button:active { transform: scale(0.97); }
    #overlay { position: fixed; inset: 0; pointer-events: none; display: flex; flex-direction: column; align-items: center; justify-content: center; z-index: 100; }
    .emoji { font-size: 130px; transition: all 0.5s ease; }
    .banner { background: rgba(0,0,0,0.85); padding: 12px 20px; border-radius: 20px; font-size: 18px; font-weight: bold; margin-top: 15px; text-align: center; max-width: 85%; }
  </style>
</head>
<body>
  <div id="login-box" class="card">
    <h2>🐟 Meet MSN</h2>
    <input id="name-input" placeholder="A te neved (pl. Anna)" />
    <input id="room-input" value="toborzo-csapat" placeholder="Szoba neve" />
    <button onclick="connect()">Belépés a szobába</button>
  </div>

  <div id="app-box" class="card" style="display:none;">
    <h3 id="welcome-title"></h3>
    <label style="font-size:13px; color:#bdc1c6;">Kinek küldöd?</label>
    <select id="target-select"><option value="ALL">Mindenkinek</option></select>
    <div class="btn-grid">
      <button onclick="sendAct('fish')">🐟 Halas pofon</button>
      <button onclick="sendAct('pat')">💆‍♂️ Buksi simi</button>
      <button onclick="sendAct('nudge')">🫨 Képernyőrezgetés</button>
    </div>
  </div>

  <div id="overlay"></div>

  <script>
    let ws, myName;
    function playSound(t) {
      try {
        const c = new (window.AudioContext || window.webkitAudioContext)(), o = c.createOscillator(), g = c.createGain();
        o.connect(g); g.connect(c.destination);
        if (t === "fish") { o.type = "triangle"; o.frequency.setValueAtTime(300, c.currentTime); o.frequency.exponentialRampToValueAtTime(55, c.currentTime + 0.25); g.gain.setValueAtTime(0.8, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.25); o.start(); o.stop(c.currentTime + 0.25); }
        else if (t === "pat") { o.type = "sine"; o.frequency.setValueAtTime(523, c.currentTime); o.frequency.setValueAtTime(659, c.currentTime + 0.12); g.gain.setValueAtTime(0.3, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.4); o.start(); o.stop(c.currentTime + 0.4); }
        else { o.type = "sawtooth"; o.frequency.setValueAtTime(140, c.currentTime); o.frequency.linearRampToValueAtTime(90, c.currentTime + 0.5); g.gain.setValueAtTime(0.4, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.5); o.start(); o.stop(c.currentTime + 0.5); }
      } catch(e) {}
    }

    function showEffect(act, snd, tgt) {
      const ov = document.getElementById("overlay");
      ov.innerHTML = "";
      const em = document.createElement("div"); em.className = "emoji";
      const bn = document.createElement("div"); bn.className = "banner";
      if (act === "fish") {
        em.textContent = "🐟"; em.style.transform = "translateX(-60vw) rotate(-45deg)";
        bn.textContent = `${snd} fejbe vágta ${tgt} kollégát egy hallal!`;
        setTimeout(() => { em.style.transform = "translateX(0) rotate(15deg) scale(1.3)"; }, 30);
      } else if (act === "pat") {
        em.textContent = "👋"; bn.textContent = `${snd} megveregette ${tgt} buksiját!`;
        let u = true; const iv = setInterval(() => { em.style.transform = u ? "translateY(-20px) rotate(-10deg)" : "translateY(15px) rotate(10deg)"; u = !u; }, 250);
        setTimeout(() => clearInterval(iv), 1600);
      } else {
        em.textContent = "🫨"; bn.textContent = `${snd} megrezgette a képernyőt!`;
        let s = 0; const iv = setInterval(() => { document.body.style.transform = s % 2 ? "translate(12px,-8px)" : "translate(-12px,8px)"; if (++s > 14) { clearInterval(iv); document.body.style.transform = ""; } }, 50);
      }
      playSound(act); ov.append(em, bn);
      setTimeout(() => { ov.innerHTML = ""; }, 2200);
    }

    function connect() {
      myName = document.getElementById("name-input").value.trim() || "Kolléga";
      const room = document.getElementById("room-input").value.trim() || "toborzo-csapat";
      const proto = location.protocol === "https:" ? "wss:" : "ws:";
      ws = new WebSocket(`${proto}//${location.host}/ws/${encodeURIComponent(room)}/${encodeURIComponent(myName)}`);
      ws.onopen = () => {
        document.getElementById("login-box").style.display = "none";
        document.getElementById("app-box").style.display = "block";
        document.getElementById("welcome-title").textContent = `Szia, ${myName}!`;
      };
      ws.onmessage = (e) => {
        const d = JSON.parse(e.data);
        if (d.type === "users") {
          const sel = document.getElementById("target-select");
          const cur = sel.value;
          sel.innerHTML = '<option value="ALL">Mindenkinek</option>';
          d.users.forEach(u => { const o = document.createElement("option"); o.value = u; o.textContent = u === myName ? `${u} (Én)` : u; sel.appendChild(o); });
          sel.value = cur || "ALL";
        } else if (d.type === "action") {
          showEffect(d.action, d.sender, d.target === "ALL" ? "mindenkit" : d.target);
        }
      };
    }

    function sendAct(act) {
      if (ws && ws.readyState === 1) {
        ws.send(JSON.stringify({ type: "action", action: act, target: document.getElementById("target-select").value }));
      }
    }
  </script>
</body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(HTML_PAGE)

async def broadcast_users(room_id: str):
    if room_id not in rooms:
        return
    msg = json.dumps({"type": "users", "users": list(rooms[room_id].keys())})
    for ws in rooms[room_id].values():
        try:
            await ws.send_text(msg)
        except Exception:
            pass

@app.websocket("/ws/{room_id}/{username}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, username: str):
    await websocket.accept()
    rooms.setdefault(room_id, {})[username] = websocket
    await broadcast_users(room_id)
    try:
        while True:
            payload = json.loads(await websocket.receive_text())
            if payload.get("type") == "action":
                target = payload.get("target")
                event_data = json.dumps({
                    "type": "action",
                    "action": payload.get("action"),
                    "sender": username,
                    "target": target
                })
                if target == "ALL":
                    for ws in rooms[room_id].values():
                        await ws.send_text(event_data)
                elif target in rooms[room_id]:
                    await rooms[room_id][target].send_text(event_data)
                    if target != username:
                        await websocket.send_text(event_data)
    except WebSocketDisconnect:
        if room_id in rooms and username in rooms[room_id]:
            del rooms[room_id][username]
            if not rooms[room_id]:
                del rooms[room_id]
            else:
                await broadcast_users(room_id)
