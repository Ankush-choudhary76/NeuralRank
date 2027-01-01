import os, re, time, uuid, threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .content import PROBLEMS
from .interviews import INTERVIEWS, PROMPTS, CASES
from .judge import available, run_code, mode
from . import auth, database

ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv("NEURALRANK_DB",str(ROOT.parent/"neuralrank.sqlite3")))
AUTH_SLOTS=threading.BoundedSemaphore(2)

@asynccontextmanager
async def lifespan(app):
    # Fail fast on invalid public database configuration before serving traffic.
    with connect():pass
    yield

app=FastAPI(title="NeuralRank",version="0.3.0",lifespan=lifespan)
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
BY_ID={p["id"]:p for p in PROBLEMS}
P_BY_ID={p["id"]:p for p in PROMPTS}

def connect():return database.connect(DB)

@app.middleware("http")
async def security(request,call_next):
    # Custom JSON request header prevents cross-origin HTML form submissions.
    # No CORS middleware is enabled. Cookies are HttpOnly and SameSite=Strict.
    if database.PUBLIC and request.method not in ("GET","HEAD","OPTIONS") and request.url.path.startswith("/api/"):
        if request.headers.get("X-NeuralRank-Request")!="1":
            return JSONResponse({"detail":"Missing same-origin request header."},status_code=403)
    content_length=request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length)>64_000:
        return JSONResponse({"detail":"Request too large."},status_code=413)
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="same-origin"
    if request.url.path not in ("/docs","/redoc") or database.PUBLIC:response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
    if request.url.path.startswith("/api/"):response.headers["Cache-Control"]="no-store"
    if database.PUBLIC:response.headers["Strict-Transport-Security"]="max-age=31536000"
    return response

def uid(req:Request,required=True):
    with connect() as db:
        user=auth.current_user(req,db)
    if user:return user["id"]
    if database.PUBLIC:
        if required:raise HTTPException(401,"Sign in to save progress and submit code.")
        return None
    user=req.headers.get("X-Practice-ID","")
    try:return str(uuid.UUID(user))
    except ValueError:
        if not required:return None
        raise HTTPException(400,"Missing or invalid local practice ID")

@app.get("/api/me")
def me(request:Request):
    with connect() as db:user=auth.current_user(request,db)
    return {"user":user,"public":database.PUBLIC,"invite_required":bool(database.PUBLIC and auth.INVITE_CODE)}

def auth_attempt(request,body,action):
    name=auth.username(body.username)
    with connect() as db:permitted=auth.rate_limit(request,name,action,db)
    if not permitted:raise HTTPException(429,"Too many authentication attempts. Try again later.")

@app.post("/api/auth/register")
def register(body:auth.Credentials,request:Request,response:Response):
    auth_attempt(request,body,"register")
    if not AUTH_SLOTS.acquire(blocking=False):raise HTTPException(429,"Sign-up is busy. Try again shortly.")
    try:
        with connect() as db:return {"user":auth.register(request,response,body,db)}
    finally:AUTH_SLOTS.release()

@app.post("/api/auth/login")
def login(body:auth.Credentials,request:Request,response:Response):
    auth_attempt(request,body,"login")
    if not AUTH_SLOTS.acquire(blocking=False):raise HTTPException(429,"Sign-in is busy. Try again shortly.")
    try:
        with connect() as db:return {"user":auth.login(request,response,body,db)}
    finally:AUTH_SLOTS.release()

@app.post("/api/auth/logout")
def logout(request:Request,response:Response):
    with connect() as db:auth.logout(request,response,db)
    return {"ok":True}

@app.get("/healthz")
def health():
    with connect() as db:db.execute("SELECT 1").fetchone()
    return {"status":"ok"}

def get_problem(slug):
    if slug not in BY_ID: raise HTTPException(404,'Problem not found')
    return BY_ID[slug]

@app.get('/')
def home(): return FileResponse(ROOT/'static'/'index.html')

@app.get('/api/problems')
def problems():
    return [{k:p[k] for k in ['id','title','topic','difficulty']} for p in PROBLEMS]

@app.get('/api/problems/{slug}')
def problem(slug:str):
    return {k:v for k,v in get_problem(slug).items() if k not in ('hidden','solution','hint')}

@app.get('/api/problems/{slug}/hint')
def hint(slug:str): return {'hint':get_problem(slug)['hint']}

@app.get('/api/problems/{slug}/solution')
def solution(slug:str): return {'solution':get_problem(slug)['solution']}

class Submission(BaseModel):
    code:str=Field(min_length=1,max_length=16000)
    submit:bool=False

@app.get('/api/judge')
def judge(): return {'available':available(),'mode':mode(),'public':database.PUBLIC,'gpu':False,'verified':False if mode()=='Remote Judge0' else available()}

@app.post('/api/problems/{slug}/run')
def execute(slug:str,body:Submission,request:Request):
    user=uid(request); p=get_problem(slug)
    tests=p['examples']+p['hidden'] if body.submit else p['examples']
    if database.PUBLIC:
        if not available():
            return {"verdict":"Judge unavailable","message":"The administrator has not configured the remote code judge.","passed":0,"total":len(tests)}
        day=int(time.time())//86400
        with connect() as db:
            ok=database.quota(db,"judge:user:"+user,day,max(1,int(os.getenv("NR_DAILY_RUNS_PER_USER","20"))))
            if ok:ok=database.quota(db,"judge:global",day,max(1,int(os.getenv("NR_DAILY_RUNS_TOTAL","100"))))
            db.execute("DELETE FROM quotas WHERE scope LIKE 'judge:%' AND bucket < ?",(day-7,))
        if not ok:raise HTTPException(429,"Daily execution quota reached. Try again tomorrow.")
    result=run_code(body.code,tests,hidden=body.submit)
    if body.submit and result['verdict'] not in ('Judge unavailable','Judge busy'):
        with connect() as db: db.execute('INSERT INTO submissions(user_id,problem,verdict,passed,total,runtime,created) VALUES (?,?,?,?,?,?,?)',(user,slug,result['verdict'],result.get('passed',0),result.get('total',0),result.get('runtime_ms'),datetime.now(timezone.utc).isoformat()))
    return result

@app.get('/api/interviews')
def interviews(): return [{k:v for k,v in i.items() if k!='answer'} for i in INTERVIEWS]

@app.get('/api/interviews/{item}')
def interview(item:str):
    found=next((i for i in INTERVIEWS if i['id']==item),None)
    if not found: raise HTTPException(404,'Not found')
    return found

@app.get('/api/prompts')
def prompts(): return [{k:v for k,v in p.items() if k not in ('checks','sample')} for p in PROMPTS]

class PromptAttempt(BaseModel):
    prompt:str=Field(min_length=1,max_length=8000)

@app.post('/api/prompts/{item}/evaluate')
def evaluate_prompt(item:str,body:PromptAttempt):
    if item not in P_BY_ID: raise HTTPException(404,'Not found')
    p=P_BY_ID[item]; text=body.prompt.lower()
    checks=[{'label':label,'passed':all(re.search(pattern,text) is not None for pattern in patterns)} for label,patterns in p['checks']]
    return {'mode':'Deterministic rubric / keyword checks (not LLM evaluation)','checks':checks,'passed':sum(x['passed'] for x in checks),'total':len(checks),'characters':len(body.prompt),'estimated_tokens':(len(body.prompt)+3)//4,'sample':p['sample']}

@app.get('/api/cases')
def cases(): return [{k:v for k,v in c.items() if k!='answer'} for c in CASES]

@app.get('/api/cases/{item}')
def case(item:str):
    found=next((c for c in CASES if c['id']==item),None)
    if not found: raise HTTPException(404,'Not found')
    return found

@app.post('/api/review/{item}')
def review(item:str,request:Request):
    user=uid(request)
    if item not in {x['id'] for x in INTERVIEWS+PROMPTS+CASES}: raise HTTPException(404,'Not found')
    with connect() as db: db.execute('INSERT INTO reviewed VALUES (?,?) ON CONFLICT(user_id,item) DO NOTHING',(user,item))
    return {'reviewed':True}

@app.get('/api/progress')
def progress(request:Request):
    user=uid(request,required=not database.PUBLIC)
    with connect() as db:
        solved=[r["problem"] for r in db.execute("SELECT DISTINCT problem FROM submissions WHERE user_id=? AND verdict='Accepted'",(user,))]
        reviewed=[r["item"] for r in db.execute('SELECT item FROM reviewed WHERE user_id=?',(user,))]
        rows=[dict(r) for r in db.execute('SELECT problem,verdict,passed,total,runtime,created FROM submissions WHERE user_id=? ORDER BY id DESC LIMIT 20',(user,))]
        count=db.execute('SELECT COUNT(*) AS total FROM submissions WHERE user_id=?',(user,)).fetchone()["total"]
    return {'solved':solved,'reviewed':reviewed,'recent':rows,'attempts':count,'total_problems':len(PROBLEMS),'total_interviews':len(INTERVIEWS),'total_prompts':len(PROMPTS),'total_cases':len(CASES)}
