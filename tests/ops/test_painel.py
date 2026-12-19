from fastapi import FastAPI
from fastapi.testclient import TestClient

from jarvis.api.ops_routes import router


def test_painel_routes(store):
    app = FastAPI()
    app.include_router(router)
    c = TestClient(app)
    t, _ = store.create("gta", "corte 1", "video-editor", "k")
    st = c.get("/ops/status").json()
    assert st["lote_esperado"] == 11 and st["tarefas"] == {"PENDING": 1}
    assert "sem dados" in st["metricas_de_audiencia"]  # nada inventado
    assert c.post(f"/ops/tasks/{t.id}/pausar").json()["state"] == "PAUSED"
    assert c.post(f"/ops/tasks/{t.id}/explodir").status_code == 400
    assert c.post(f"/ops/tasks/{t.id}/pausar").status_code == 409
    assert len(c.get("/ops/agents").json()) == 43
    assert c.get("/ops/graph/undefined").json()["niveis"]
    assert "JARVIS" in c.get("/ops/painel").text
