"""Account isolation, quota, CSRF and remote protocol regression tests."""
import base64
import json
import uuid
from contextlib import contextmanager
import httpx
from fastapi.testclient import TestClient
from app import main, database, auth, judge, remote_judge

def test_accounts(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB",tmp_path/"accounts.sqlite3")
    a=TestClient(main.app,base_url="https://testserver")
    b=TestClient(main.app,base_url="https://testserver")
    payload={"username":"ankush_test","password":"long-test-password"}
    r=a.post("/api/auth/register",json=payload)
    assert r.status_code==200,r.text
    assert "HttpOnly" in r.headers["set-cookie"]
    assert "password" not in a.get("/api/me").text
    assert b.post("/api/auth/register",json=payload).status_code==409
    assert b.post("/api/auth/login",json={**payload,"password":"wrong-password"}).status_code==401
    assert a.post("/api/review/i001").status_code==200
    assert a.get("/api/progress").json()["reviewed"]==["i001"]
    assert b.post("/api/auth/register",json={**payload,"username":"friend_test"}).status_code==200
    assert b.get("/api/progress").json()["reviewed"]==[]
    assert a.post("/api/auth/logout").status_code==200
    assert a.get("/api/me").json()["user"] is None
    assert a.post("/api/auth/login",json=payload).status_code==200
    assert a.get("/api/progress").json()["reviewed"]==["i001"]

def test_public_guard(tmp_path,monkeypatch):
    # Simulate the production request gates with an isolated SQLite test database.
    # PostgreSQL itself is tested separately by the postgres CI integration job.
    db_path=tmp_path/"public.sqlite3"
    original=database.connect
    @contextmanager
    def local_test_db(path=None):
        monkeypatch.setattr(database,"PUBLIC",False)
        try:
            with original(db_path) as db:
                monkeypatch.setattr(database,"PUBLIC",True)
                yield db
        finally:monkeypatch.setattr(database,"PUBLIC",True)
    monkeypatch.setattr(main,"connect",local_test_db)
    monkeypatch.setattr(database,"PUBLIC",True)
    monkeypatch.setattr(auth,"INVITE_CODE","beta-test")
    c=TestClient(main.app,base_url="https://testserver")
    h={"X-NeuralRank-Request":"1","X-Practice-ID":str(uuid.uuid4())}
    assert c.get("/api/progress",headers=h).json()["solved"]==[]
    assert c.post("/api/review/i001",headers=h).status_code==401
    assert c.post("/api/review/i001").status_code==403
    payload={"username":"beta_user","password":"long-test-password","invite":"wrong"}
    assert c.post("/api/auth/register",json=payload,headers=h).status_code==403
    payload["invite"]="beta-test"
    r=c.post("/api/auth/register",json=payload,headers=h)
    assert r.status_code==200,r.text
    assert "Secure" in r.headers["set-cookie"]
    assert c.post("/api/review/i001",headers=h).status_code==200
    monkeypatch.setattr(main,"available",lambda:True)
    monkeypatch.setattr(main,"run_code",lambda code,tests,hidden=False:{"verdict":"Accepted","passed":len(tests),"total":len(tests)})
    monkeypatch.setenv("NR_DAILY_RUNS_PER_USER","1")
    body={"code":"def solve(a,b): return []","submit":True}
    assert c.post("/api/problems/two-sum/run",json=body,headers=h).json()["verdict"]=="Accepted"
    assert c.post("/api/problems/two-sum/run",json=body,headers=h).status_code==429

def test_remote_judge(monkeypatch):
    monkeypatch.setenv("JUDGE0_URL","https://judge.example")
    monkeypatch.setenv("JUDGE0_API_KEY","test-secret")
    calls=[]
    def handler(req):
        calls.append(req)
        assert req.headers["X-Auth-Token"]=="test-secret"
        if req.method=="POST":
            data=json.loads(req.content)
            stdin=json.loads(base64.b64decode(data["stdin"]))
            assert stdin["inputs"]==[[[1,2,3]]]
            assert "expected" not in stdin
            assert data["enable_network"] is False
            return httpx.Response(201,json={"token":"test-token-123"})
        return httpx.Response(200,json={"status":{"id":3},"stdout":base64.b64encode(b'{"results":[{"value":6}]}').decode()})
    real=httpx.Client
    monkeypatch.setattr(remote_judge.httpx,"Client",lambda **kwargs:real(transport=httpx.MockTransport(handler),**kwargs))
    tests=[{"args":[[1,2,3]],"expected":6}]
    r=remote_judge.execute("def solve(x):return sum(x)",tests,True,judge.equal)
    assert r["verdict"]=="Accepted" and r["passed"]==1 and "expected" not in r["cases"][0]
    assert len(calls)==2
    wrong=remote_judge.execute("def solve(x):return sum(x)",[{"args":[[1,2,3]],"expected":7}],False,judge.equal)
    assert wrong["verdict"]=="Wrong answer"
    assert wrong["cases"][0]["actual"]==6

def test_remote_failure(monkeypatch):
    monkeypatch.delenv("JUDGE0_URL",raising=False)
    assert remote_judge.execute("pass",[],False,judge.equal)["verdict"]=="Judge unavailable"
