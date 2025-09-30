import asyncio
import json
import os
from collections import deque
from datetime import datetime, timezone
from typing import Optional, List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

AUTH_TOKEN = os.getenv("ALERT_TOKEN", "whateveryouwantittobe")  # set via systemd env

app = FastAPI(title="Alert API", version="1.0")

# Store a tiny backlog
BACKLOG_MAX = int(os.getenv("BACKLOG_MAX", "200"))
backlog = deque(maxlen=BACKLOG_MAX)

# WebSocket client set + broadcast queue
clients = set()  # set[WebSocket]
broadcast_q: "asyncio.Queue[dict]" = asyncio.Queue()

class Alert(BaseModel):
    service: str = Field(..., description="systemd unit or logical service name")
    status: str = Field(..., description="e.g., failed|ok|warn")
    host: Optional[str] = None
    details: Optional[str] = None
    ts: Optional[str] = None  # ISO8601; server will fill if missing

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

async def broadcaster():
    """Fan out alerts to all active websocket clients."""
    while True:
        event = await broadcast_q.get()
        # keep in backlog
        backlog.append(event)
        # fan out
        dead = []
        for ws in list(clients):
            try:
                await ws.send_text(json.dumps(event, ensure_ascii=False))
            except Exception:
                dead.append(ws)
        for d in dead:
            try:
                clients.remove(d)
            except KeyError:
                pass

@app.on_event("startup")
async def _startup():
    asyncio.create_task(broadcaster())
    
def verify_token(req: Request):
    token = req.headers.get("x-alert-token") or req.query_params.get("token")
    if token != AUTH_TOKEN:
        raise HTTPException(status_code=401, detail="unauthorized")

@app.post("/alert")
async def receive_alert(req: Request):
    verify_token(req)
    data = await req.json()
    alert = Alert(**data)
    if not alert.ts:
        alert.ts = now_iso()
    if not alert.host:
        # try to infer host from header if caller provides it
        alert.host = req.headers.get("x-alert-host")
    event = alert.model_dump()
    await broadcast_q.put(event)
    return {"ok": True}

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    # send backlog on join
    for ev in list(backlog):
        await ws.send_text(json.dumps(ev, ensure_ascii=False))
    try:
        while True:
            # no need to receive; keep alive pings
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        clients.discard(ws)

@app.get("/events")
async def sse_events(request: Request):
    verify_token(request)
    async def event_stream():
        # send backlog first
        for ev in list(backlog):
            yield f"data: {json.dumps(ev)}\n\n"
        # then live stream
        q: asyncio.Queue = asyncio.Queue()
        # local task to tee from global queue: we’ll piggyback by pushing into global and also here
        # simpler approach: poll a shared async condition
        last_len = len(backlog)
        try:
            while True:
                await asyncio.sleep(0.5)
                # naive tailing: if backlog grew, emit new items
                if len(backlog) > last_len:
                    for ev in list(backlog)[last_len:]:
                        yield f"data: {json.dumps(ev)}\n\n"
                    last_len = len(backlog)
        except asyncio.CancelledError:
            return
    return HTMLResponse(event_stream(), media_type="text/event-stream")

# Simple built-in test page (optional)
@app.get("/")
def index():
    return HTMLResponse("""
<!doctype html>
<meta charset="utf-8">
<title>Alerts</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 20px; }
  .row { padding: 8px 10px; margin: 6px 0; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
  .ok { border-left: 6px solid #2ecc71; }
  .warn { border-left: 6px solid #f1c40f; }
  .failed, .crit { border-left: 6px solid #e74c3c; }
  .meta { color:#666; font-size: 12px; }
  .svc { font-weight:700; }
</style>
<h1>Live Alerts</h1>
<div id="list"></div>
<script>
const list = document.getElementById('list');
function add(ev) {
  const div = document.createElement('div');
  div.className = 'row ' + (ev.status || 'warn');
  div.innerHTML = `
    <div><span class="svc">${ev.service}</span> → <b>${ev.status}</b></div>
    <div class="meta">${ev.host || "unknown"} • ${ev.ts}</div>
    ${ev.details ? `<pre>${ev.details}</pre>` : ''}
  `;
  list.prepend(div);
}
function connect() {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  const ws = new WebSocket(`${proto}://${location.host}/ws`);
  console.log(ws);
  ws.onmessage = (e)=> add(JSON.parse(e.data));
  ws.onclose = ()=> setTimeout(connect, 1500);
}
connect();
</script>
""")

