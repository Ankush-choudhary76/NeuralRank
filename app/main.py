import json, os, re, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .content import PROBLEMS
from .interviews import INTERVIEWS, PROMPTS, CASES
from .judge import available, run_code

ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv('NEURALRANK_DB',str(ROOT.parent/'neuralrank.sqlite3')))
app=FastAPI(title='NeuralRank',version='0.2.0')
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
BY_ID={p['id']:p for p in PROBLEMS}
P_BY_ID={p['id']:p for p in PROMPTS}

def connect():
    db=sqlite3.connect(DB,timeout=10); db.row_factory=sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY, user_id TEXT, problem TEXT, verdict TEXT, passed INTEGER, total INTEGER, runtime REAL, created TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS reviewed (user_id TEXT, item TEXT, PRIMARY KEY(user_id,item))')
    return db

def uid(req:Request):
    user=req.headers.get('X-Practice-ID','')
    try: return str(uuid.UUID(user))
    except ValueError: raise HTTPException(400,'Missing or invalid local practice ID')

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
def judge(): return {'available':available(),'mode':'Docker CPU judge','gpu':False}

@app.post('/api/problems/{slug}/run')
def execute(slug:str,body:Submission,request:Request):
    user=uid(request); p=get_problem(slug)
    tests=p['examples']+p['hidden'] if body.submit else p['examples']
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
    with connect() as db: db.execute('INSERT OR IGNORE INTO reviewed VALUES (?,?)',(user,item))
    return {'reviewed':True}

@app.get('/api/progress')
def progress(request:Request):
    user=uid(request)
    with connect() as db:
        solved=[r[0] for r in db.execute("SELECT DISTINCT problem FROM submissions WHERE user_id=? AND verdict='Accepted'",(user,))]
        reviewed=[r[0] for r in db.execute('SELECT item FROM reviewed WHERE user_id=?',(user,))]
        rows=[dict(r) for r in db.execute('SELECT problem,verdict,passed,total,runtime,created FROM submissions WHERE user_id=? ORDER BY id DESC LIMIT 20',(user,))]
        count=db.execute('SELECT COUNT(*) FROM submissions WHERE user_id=?',(user,)).fetchone()[0]
    return {'solved':solved,'reviewed':reviewed,'recent':rows,'attempts':count,'total_problems':len(PROBLEMS),'total_interviews':len(INTERVIEWS),'total_prompts':len(PROMPTS),'total_cases':len(CASES)}
