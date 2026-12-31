from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main
from app.config import settings
from app.db.models import AICall, Base, Embedding, Image, ImageMeta

A, B = {"X-API-Key": "a"}, {"X-API-Key": "b"}


def test_tenants_cannot_see_each_others_data(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine)
    monkeypatch.setattr(app.main, "SessionLocal", sessions)
    monkeypatch.setattr(settings, "tenant_api_keys", "a:default,b:other")
    client = TestClient(app.main.app)

    post = client.post("/posts", headers=A, json={"title": "t", "body": "b", "subject": "wolf"}).json()["id"]
    with sessions() as db:
        db.info["tenant"] = "default"
        image = Image(path="w.jpg", sha256="1")
        db.add(image)
        db.flush()
        model = settings.embedding_model
        db.add_all([
            ImageMeta(image_id=image.id, subject="wolf", category="animal", caption="c",
                      confidence=0.9, flagged=False),
            Embedding(owner_type="image", owner_id=image.id, model=model, vector=[1.0]),
            Embedding(owner_type="post", owner_id=post, model=model, vector=[1.0]),
            AICall(kind="vision", model="m", tokens=1, cost_usd=1.0),
        ])
        db.commit()

    suggestion = client.get(f"/posts/{post}/images", headers=A).json()["suggestions"][0]
    sid = suggestion["suggestion_id"]
    job = client.post("/images/batch", headers={**A, "Idempotency-Key": "k"}).json()["id"]

    for path in ("/posts", "/suggestions", "/images/metadata"):
        assert client.get(path, headers=A).json()
        assert client.get(path, headers=B).json() == []
    assert client.get("/costs", headers=B).json() == {"estimated_total_usd": 0, "calls": []}
    for path in (f"/posts/{post}/images", f"/suggestions/{sid}", f"/jobs/{job}"):
        assert client.get(path, headers=B).status_code == 404
    assert client.post(f"/suggestions/{sid}/approve", headers=B).status_code == 404
    assert client.post(f"/posts/{post}/check", headers=B, json={"image_id": 1}).status_code == 404

    # the same idempotency key is a separate job for each tenant
    other = client.post("/images/batch", headers={**B, "Idempotency-Key": "k"}).json()["id"]
    assert other != job
    assert client.get("/posts").status_code == 401
