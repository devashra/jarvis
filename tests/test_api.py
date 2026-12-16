from fastapi.testclient import TestClient

from jarvis.api.server import app


def test_api_health_run_and_websocket():
    with TestClient(app) as c:
        assert c.get("/health").json()["status"] == "ok"
        names = {p["name"]: p for p in c.get("/providers").json()}
        assert names["offline"]["configured"] and not names["anthropic"]["configured"]
        r = c.post("/run", json={"request": "escreva um roteiro curto"}).json()
        assert r["results"] and r["review"]
        with c.websocket_connect("/ws") as ws:
            ws.send_json({"type": "ping"})
            assert ws.receive_json() == {"type": "pong"}
