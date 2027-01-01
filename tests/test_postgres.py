import os
import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.mark.skipif(not os.getenv("DATABASE_URL"),reason="Postgres integration database not configured")
def test_postgres_roundtrip():
    c=TestClient(app,base_url="https://testserver")
    h={"X-NeuralRank-Request":"1"}
    u="nr_"+uuid.uuid4().hex[:16]
    r=c.post("/api/auth/register",headers=h,json={"username":u,"password":"test-long-password"})
    assert r.status_code==200,r.text
    assert c.post("/api/review/i002",headers=h).status_code==200
    assert c.get("/api/progress").json()["reviewed"]==["i002"]
    assert c.post("/api/auth/logout",headers=h).status_code==200
    assert c.get("/api/me").json()["user"] is None
