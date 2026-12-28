import json

from fastapi.testclient import TestClient

from backend import db
from backend.api import app

client = TestClient(app)


def test_images_are_listed_and_served():
    assert client.get("/api/images").json() == {"version": 0, "runs": []}  # not drawn yet

    file = "some_lead/run-1/rate-bars.png"
    image = {"file": file, "type": "bars", "title": "Part"}
    run = {
        "slug": "some_lead",
        "title": "t",
        "run_id": 1,
        "finished_at": None,
        "parameters": {"n": 1},
        "images": [image],
    }
    (db.GRAPHS_DIR / file).parent.mkdir(parents=True)
    (db.GRAPHS_DIR / file).write_bytes(b"png")
    (db.GRAPHS_DIR / "images.json").write_text(json.dumps([run]), encoding="utf-8")

    gallery = client.get("/api/images").json()
    assert gallery["runs"] == [run]
    assert gallery["version"] > 0
    served = client.get(f"/api/images/files/{file}")
    assert served.content == b"png"
    assert served.headers["content-type"] == "image/png"
    assert client.get("/api/images/files/../test.db").status_code == 404
    assert client.get("/api/images/files/%2e%2e/test.db").status_code == 404
