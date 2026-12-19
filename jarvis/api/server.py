"""API do JARVIS: REST + Server-Sent Events + WebSocket para a interface (Windows e iPhone via navegador)."""

from __future__ import annotations

import asyncio
import json
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from jarvis.agents.graph import AGENTS, build_graph
from jarvis.api.ops_routes import router as ops_router
from jarvis.llm import providers as P
from jarvis.llm.router import ModelRouter
from jarvis.memory.store import MemoryStore

STATE: dict = {}
EVENTS: asyncio.Queue = asyncio.Queue()


@asynccontextmanager
async def lifespan(app: FastAPI):
    router = ModelRouter()
    memory = MemoryStore()
    STATE.update(router=router, memory=memory, graph=build_graph(router, memory))
    yield


app = FastAPI(title="J.A.R.V.I.S. API", version="0.1.0", lifespan=lifespan)
app.include_router(ops_router)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])


class RunRequest(BaseModel):
    request: str = Field(min_length=1, max_length=8000)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "agents": list(AGENTS), "memories": STATE["memory"].count()}


@app.get("/providers")
def providers() -> list[dict]:
    return [
        {"name": s.name, "configured": P.is_configured(s), "free": s.is_free, "capabilities": s.capabilities}
        for s in STATE["router"].specs.values()
    ]


@app.post("/run")
async def run(body: RunRequest) -> dict:
    run_id = uuid.uuid4().hex[:8]
    await EVENTS.put({"type": "run.started", "id": run_id, "request": body.request})
    out = await asyncio.to_thread(STATE["graph"].invoke, {"request": body.request})
    for line in out.get("trace", []):
        await EVENTS.put({"type": "agent.trace", "id": run_id, "message": line})
    await EVENTS.put({"type": "run.finished", "id": run_id, "review": out.get("review")})
    return {"id": run_id, "results": out.get("results", []), "review": out.get("review"), "trace": out.get("trace")}


@app.get("/events")
async def events() -> StreamingResponse:
    async def gen():
        yield "event: ready\ndata: {}\n\n"
        while True:
            ev = await EVENTS.get()
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.websocket("/ws")
async def ws(socket: WebSocket) -> None:
    await socket.accept()
    try:
        while True:
            msg = await socket.receive_json()
            if msg.get("type") == "ping":
                await socket.send_json({"type": "pong"})
            elif msg.get("type") == "run":
                out = await asyncio.to_thread(STATE["graph"].invoke, {"request": str(msg.get("request", ""))[:8000]})
                await socket.send_json({"type": "result", "review": out.get("review"), "trace": out.get("trace")})
    except WebSocketDisconnect:
        return
