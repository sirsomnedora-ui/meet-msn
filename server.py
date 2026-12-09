import json
from datetime import datetime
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
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Toborzó MSN & Chat</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: 'Segoe UI', Roboto, sans-serif;
      background: #18191a;
      color: #e4e6eb;
      margin: 0;
      height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }
    /* Belépő kártya */
    #login-box {
      background: #242526;
      padding: 28px;
      border-radius: 16px;
      box-shadow: 0 8px 30px rgba(0,0,0,0.5);
      width: 340px;
      text-align: center;
    }
    #login-box h2 { margin-top: 0; }
    input, select {
      width: 100%;
      padding: 10px 12px;
      margin: 8px 0;
      border-radius: 8px;
      border: 1px solid #3e4042;
      background: #3a3b3c;
      color: white;
      font-size: 14px;
      outline: none;
    }
    input:focus, select:focus { border-color: #8ab4f8; }
    .primary-btn {
      width: 100%;
      padding: 12px;
      margin-top: 10px;
      border: none;
      border-radius: 8px;
      background: #8ab4f8;
      color: #18191a;
      font-size: 15px;
      font-weight: bold;
      cursor: pointer;
    }
    .primary-btn:hover { background: #aecbfa; }

    /* Fő felület: balra reakciók, jobbra közös chat */
    #main-app {
      display: none;
      width: 95vw;
      max-width: 960px;
      height: 90vh;
      background: #242526;
      border-radius: 16px;
      box-shadow: 0 8px 30px rgba(0,0,0,0.5);
      overflow: hidden;
      flex-direction: row;
    }
    .left-panel {
      width: 350px;
      padding: 18px;
      border-right: 1px solid #3e4042;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      background: #202124;
      overflow-y: auto;
    }
    .online-badge {
      display: inline-block;
      background: #2d4a36;
      color: #81c995;
      padding: 4px 10px;
      border-radius: 12px;
      font-size: 12px;
      font-weight: 600;
      margin-bottom: 10px;
    }
    .btn-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-top: 10px;
    }
    .act-btn {
      padding: 9px 6px;
      border: 1px solid #3e4042;
      border-radius: 10px;
      background: #292a2d;
      color: #e4e6eb;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      transition: 0.15s;
    }
    .act-btn span.ico { font-size: 22px; }
    .act-btn:hover { background: #3c4043; border-color: #8ab4f8; transform: translateY(-2px); }
    .act-btn:active { transform: scale(0.96); }

    /* Közös csevegő rész */
    .chat-panel {
      flex: 1;
      display: flex;
      flex-direction: column;
      background: #242526;
    }
    .chat-header {
      padding: 14px 20px;
      border-bottom: 1px solid #3e4042;
      font-weight: bold;
      font-size: 15px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    #chat-messages {
      flex: 1;
      padding: 16px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .msg-bubble {
      background: #3a3b3c;
      padding: 9px 13px;
      border-radius: 12px;
      max-width: 80%;
      align-self: flex-start;
      line-height: 1.4;
      font-size: 14px;
      word-wrap: break-word;
    }
    .msg-bubble.mine {
      background: #2b5278;
      align-self: flex-end;
    }
    .msg-meta {
      font-size: 11px;
      color: #b0b3b8;
      margin-bottom: 3px;
      font-weight: 600;
    }
    .sys-event {
      align-self: center;
      background: rgba(138, 180, 248, 0.14);
      color: #8ab4f8;
      padding: 6px 14px;
      border-radius: 20px;
      font-size: 13px;
      font-weight: 600;
      text-align: center;
    }
    .chat-input-area {
      padding: 12px 16px;
      border-top: 1px solid #3e4042;
      display: flex;
      gap: 10px;
    }
    .chat-input-area input { margin: 0; flex: 1; }
    .send-btn {
      padding: 0 18px;
      border: none;
      border-radius: 8px;
      background: #8ab4f8;
      color: #18191a;
      font-weight: bold;
      cursor: pointer;
    }
    .send-btn:hover { background: #aecbfa; }

    /* Animációs réteg */
    #overlay {
      position: fixed;
      inset: 0;
      pointer-events: none;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      z-index: 999;
    }
    .emoji { font-size: 130px; transition: all 0.45s ease; }
    .banner {
      background: rgba(0,0,0,0.88);
      color: white;
      padding: 12px 24px;
      border-radius: 24px;
      font-size: 19px;
      font-weight: bold;
      margin-top: 14px;
      text-align: center;
      max-width: 85%;
    }

    @media (max-width: 760px) {
      #main-app { flex-direction: column; height: 96vh; }
      .left-panel { width: 100%; max-height: 45vh; border-right: none; border-bottom: 1px solid #3e4042; }
      .btn-grid { grid-template-columns: repeat(3, 1fr); }
    }
  </style>
</head>
<body>

  <div id="login-box">
    <h2>🐟 Toborzó MSN</h2>
    <p style="font-size:13px; color:#b0b3b8;">Közös csapat-csevegő és reakciófal</p>
    <input id="name-input" placeholder="A te neved (pl. Dóra)" />
    <input id="room-input" value="toborzo-csapat" placeholder="Szoba neve" />
    <button class="primary-btn" onclick="connect()">Belépés a szobába</button>
  </div>

  <div id="main-app">
    <div class="left-panel">
      <div>
        <h3 id="welcome-title" style="margin: 0 0 6px 0;"></h3>
        <div id="online-count" class="online-badge">1 fő online</div>

        <label style="display:block; font-size:13px; color:#b0b3b8; margin-top:4px;">Kinek küldöd a reakciót?</label>
        <select id="target-select">
          <option value="ALL">Mindenkinek</option>
        </select>

        <div class="btn-grid">
          <button class="act-btn" onclick="sendAct('fish')"><span class="ico">🐟</span>Halas pofon</button>
          <button class="act-btn" onclick="sendAct('pat')"><span class="ico">💆‍♂️</span>Buksi simi</button>
          <button class="act-btn" onclick="sendAct('nudge')"><span class="ico">🫨</span>Rezgetés</button>
          <button class="act-btn" onclick="sendAct('coffee')"><span class="ico">☕</span>Kávé meghívás</button>
          <button class="act-btn" onclick="sendAct('pancake')"><span class="ico">🥞</span>Palacsinta</button>
          <button class="act-btn" onclick="sendAct('smoke')"><span class="ico">🚬</span>Cigi szünet</button>
          <button class="act-btn" onclick="sendAct('alcohol')"><span class="ico">🥂</span>Alkohol</button>
          <button class="act-btn" onclick="sendAct('chill')"><span class="ico">💊</span>Nyugtató</button>
          <button class="act-btn" onclick="sendAct('clap')"><span class="ico">👏</span>Taps / Pacsi</button>
          <button class="act-btn" onclick="sendAct('fire')"><span class="ico">🔥</span>Zseni vagy!</button>
        </div>
      </div>

      <div style="font-size:11.5px; color:#80868b; text-align:center; margin-top:12px;">
        Minden reakció és üzenet közös a szobában.
      </div>
    </div>

    <div class="chat-panel">
      <div class="chat-header">
        <span>💬 Közös csapat-csevegő</span>
        <span id="room-label" style="font-size:12px; color:#b0b3b8; font-weight:normal;"></span>
      </div>
      <div id="chat-messages"></div>
      <div class="chat-input-area">
        <input id="chat-input" placeholder="Írj üzenetet a csapatnak... (Enter)" onkeydown="if(event.key==='Enter') sendChat()" />
        <button class="send-btn" onclick="sendChat()">Küldés</button>
      </div>
    </div>
  </div>

  <div id="overlay"></div>

  <script>
    let ws, myName;

    function playSound(t) {
      try {
        const c = new (window.AudioContext || window.webkitAudioContext)(), o = c.createOscillator(), g = c.createGain();
        o.connect(g); g.connect(c.destination);
        if (t === "fish") {
          o.type = "triangle"; o.frequency.setValueAtTime(300, c.currentTime); o.frequency.exponentialRampToValueAtTime(55, c.currentTime + 0.25);
          g.gain.setValueAtTime(0.8, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.25);
          o.start(); o.stop(c.currentTime + 0.25);
        } else if (t === "nudge") {
          o.type = "sawtooth"; o.frequency.setValueAtTime(140, c.currentTime); o.frequency.linearRampToValueAtTime(90, c.currentTime + 0.5);
          g.gain.setValueAtTime(0.4, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.5);
          o.start(); o.stop(c.currentTime + 0.5);
        } else if (t === "chill" || t === "smoke") {
          o.type = "sine"; o.frequency.setValueAtTime(392, c.currentTime); o.frequency.exponentialRampToValueAtTime(261, c.currentTime + 0.55);
          g.gain.setValueAtTime(0.28, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.55);
          o.start(); o.stop(c.currentTime + 0.55);
        } else if (t === "alcohol" || t === "clap" || t === "fire") {
          o.type = "sine"; o.frequency.setValueAtTime(523, c.currentTime); o.frequency.setValueAtTime(659, c.currentTime + 0.08); o.frequency.setValueAtTime(784, c.currentTime + 0.16);
          g.gain.setValueAtTime(0.3, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.45);
          o.start(); o.stop(c.currentTime + 0.45);
        } else {
          o.type = "sine"; o.frequency.setValueAtTime(523, c.currentTime); o.frequency.setValueAtTime(659, c.currentTime + 0.12);
          g.gain.setValueAtTime(0.3, c.currentTime); g.gain.exponentialRampToValueAtTime(0.01, c.currentTime + 0.4);
          o.start(); o.stop(c.currentTime + 0.4);
        }
      } catch(e) {}
    }

    function appendSystemMsg(text) {
      const box = document.getElementById("chat-messages");
      const div = document.createElement("div");
      div.className = "sys-event";
      div.textContent = text;
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    }

    function appendChatMsg(sender, text, time) {
      const box = document.getElementById("chat-messages");
      const div = document.createElement("div");
      div.className = "msg-bubble" + (sender === myName ? " mine" : "");
      const meta = document.createElement("div");
      meta.className = "msg-meta";
      meta.textContent = `${sender} • ${time}`;
      const body = document.createElement("div");
      body.textContent = text;
      div.append(meta, body);
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    }

    function showEffect(act, snd, tgt) {
      const ov = document.getElementById("overlay");
      ov.innerHTML = "";
      const em = document.createElement("div"); em.className = "emoji";
      const bn = document.createElement("div"); bn.className = "banner";
      let logText = "";

      if (act === "fish") {
        em.textContent = "🐟"; em.style.transform = "translateX(-60vw) rotate(-45deg)";
        logText = `🐟 ${snd} fejbe vágta ${tgt} kollégát egy nagy hallal!`;
        setTimeout(() => { em.style.transform = "translateX(0) rotate(15deg) scale(1.3)"; }, 30);
      } else if (act === "pat") {
        em.textContent = "👋";
        logText = `💆‍♂️ ${snd} megveregette ${tgt} buksiját!`;
        let u = true; const iv = setInterval(() => { em.style.transform = u ? "translateY(-20px) rotate(-10deg)" : "translateY(15px) rotate(10deg)"; u = !u; }, 250);
        setTimeout(() => clearInterval(iv), 1600);
      } else if (act === "coffee") {
        em.textContent = "☕";
        logText = `☕ ${snd} meghívta ${tgt} kollégát egy virtuális kávéra!`;
        em.style.transform = "scale(0.5)";
        setTimeout(() => { em.style.transform = "scale(1.25) rotate(-8deg)"; }, 30);
      } else if (act === "pancake") {
        em.textContent = "🥞";
        logText = `🥞 ${snd} megkínálta ${tgt} kollégát egy friss palacsintával!`;
        em.style.transform = "translateY(-40px) rotate(-180deg) scale(0.6)";
        setTimeout(() => { em.style.transform = "translateY(0) rotate(0deg) scale(1.3)"; }, 30);
      } else if (act === "smoke") {
        em.textContent = "🚬";
        logText = `🚬 ${snd} elhívta ${tgt} kollégát egy cigi szünetre!`;
        em.style.transform = "translateX(-30px) scale(0.8)";
        setTimeout(() => { em.style.transform = "translateX(15px) scale(1.25)"; }, 30);
      } else if (act === "alcohol") {
        em.textContent = "🥂";
        logText = `🥂 ${snd} megkínálta ${tgt} kollégát egy kis lélekerősítővel!`;
        let t = true; const iv = setInterval(() => { em.style.transform = t ? "rotate(-18deg) scale(1.25)" : "rotate(18deg) scale(1.25)"; t = !t; }, 250);
        setTimeout(() => clearInterval(iv), 1500);
      } else if (act === "chill") {
        em.textContent = "💊";
        logText = `💊 ${snd} adott egy nyugtatót ${tgt} kollégának!`;
        em.style.transform = "translateY(-50px) scale(0.7)";
        setTimeout(() => { em.style.transform = "translateY(10px) scale(1.25)"; }, 30);
      } else if (act === "clap") {
        em.textContent = "👏";
        logText = `👏 ${snd} megtapsolta ${tgt} teljesítményét!`;
        let s = true; const iv = setInterval(() => { em.style.transform = s ? "scale(1.3)" : "scale(0.95)"; s = !s; }, 220);
        setTimeout(() => clearInterval(iv), 1500);
      } else if (act === "fire") {
        em.textContent = "🔥";
        logText = `🔥 ${snd} szerint ${tgt} egyszerűen zseniális!`;
        em.style.transform = "translateY(40px) scale(0.6)";
        setTimeout(() => { em.style.transform = "translateY(-10px) scale(1.35)"; }, 30);
      } else {
        em.textContent = "🫨";
        logText = `🫨 ${snd} megrezgette a képernyőt!`;
        let s = 0; const iv = setInterval(() => { document.body.style.transform = s % 2 ? "translate(12px,-8px)" : "translate(-12px,8px)"; if (++s > 14) { clearInterval(iv); document.body.style.transform = ""; } }, 50);
      }

      bn.textContent = logText;
      appendSystemMsg(logText);
      playSound(act);
      ov.append(em, bn);
      setTimeout(() => { ov.innerHTML = ""; }, 2200);
    }

    function connect() {
      myName = document.getElementById("name-input").value.trim() || "Kolléga";
      const room = document.getElementById("room-input").value.trim() || "toborzo-csapat";
      const proto = location.protocol === "https:" ? "wss:" : "ws:";
      ws = new WebSocket(`${proto}//${location.host}/ws/${encodeURIComponent(room)}/${encodeURIComponent(myName)}`);

      ws.onopen = () => {
        document.getElementById("login-box").style.display = "none";
        document.getElementById("main-app").style.display = "flex";
        document.getElementById("welcome-title").textContent = `Szia, ${myName}!`;
        document.getElementById("room-label").textContent = `Szoba: ${room}`;
      };

      ws.onmessage = (e) => {
        const d = JSON.parse(e.data);
        if (d.type === "users") {
          const sel = document.getElementById("target-select");
          const cur = sel.value || "ALL";
          sel.innerHTML = '<option value="ALL">Mindenkinek</option>';
          d.users.forEach(u => {
            const o = document.createElement("option");
            o.value = u;
            o.textContent = u === myName ? `${u} (Én)` : u;
            sel.appendChild(o);
          });
          sel.value = [...sel.options].some(o => o.value === cur) ? cur : "ALL";
          document.getElementById("online-count").textContent = `${d.users.length} fő online`;
        } else if (d.type === "action") {
          showEffect(d.action, d.sender, d.target === "ALL" ? "mindenkit" : d.target);
        } else if (d.type === "chat") {
          appendChatMsg(d.sender, d.text, d.time);
        } else if (d.type === "system") {
          appendSystemMsg(d.text);
        }
      };

      ws.onclose = () => appendSystemMsg("⚠️ A kapcsolat megszakadt a szerverrel. Frissítsd az oldalt!");
    }

    function sendAct(act) {
      if (ws && ws.readyState === 1) {
        ws.send(JSON.stringify({
          type: "action",
          action: act,
          target: document.getElementById("target-select").value || "ALL"
        }));
      }
    }

    function sendChat() {
      const inp = document.getElementById("chat-input");
      const txt = inp.value.trim();
      if (!txt || !ws || ws.readyState !== 1) return;
      ws.send(JSON.stringify({ type: "chat", text: txt }));
      inp.value = "";
    }
  </script>
</body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(HTML_PAGE)

async def broadcast(room_id: str, data: dict):
    if room_id not in rooms:
        return
    msg = json.dumps(data)
    for ws in list(rooms[room_id].values()):
        try:
            await ws.send_text(msg)
        except Exception:
            pass

async def broadcast_users(room_id: str):
    if room_id in rooms:
        await broadcast(room_id, {"type": "users", "users": list(rooms[room_id].keys())})

@app.websocket("/ws/{room_id}/{username}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, username: str):
    await websocket.accept()
    rooms.setdefault(room_id, {})[username] = websocket
    await broadcast_users(room_id)
    await broadcast(room_id, {"type": "system", "text": f"👋 {username} belépett a szobába."})

    try:
        while True:
            payload = json.loads(await websocket.receive_text())
            p_type = payload.get("type")

            if p_type == "action":
                target = payload.get("target") or "ALL"
                event_data = {
                    "type": "action",
                    "action": payload.get("action"),
                    "sender": username,
                    "target": target
                }
                await broadcast(room_id, event_data)

            elif p_type == "chat":
                text = str(payload.get("text", "")).strip()
                if text:
                    now = datetime.now().strftime("%H:%M")
                    await broadcast(room_id, {
                        "type": "chat",
                        "sender": username,
                        "text": text,
                        "time": now
                    })

    except WebSocketDisconnect:
        if room_id in rooms and username in rooms[room_id]:
            del rooms[room_id][username]
            if not rooms[room_id]:
                del rooms[room_id]
            else:
                await broadcast_users(room_id)
                await broadcast(room_id, {"type": "system", "text": f"🚪 {username} kilépett."})
