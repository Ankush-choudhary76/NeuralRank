import copy, uuid
import pytest
from fastapi.testclient import TestClient
from app.content import PROBLEMS
from app.interviews import INTERVIEWS, PROMPTS, CASES
from app.judge import equal
from app import main
from judge.runner import run

@pytest.mark.parametrize('p',PROBLEMS,ids=[p['id'] for p in PROBLEMS])
def test_reference(p):
    tests=p['examples']+p['hidden']; result=run({'code':p['solution'],'inputs':[copy.deepcopy(t['args']) for t in tests]})
    assert 'error' not in result,result
    for row,t in zip(result['results'],tests): assert 'value' in row and equal(row['value'],t['expected']),(p['id'],row,t)

def test_api(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'test.sqlite3')
    c=TestClient(main.app); h={'X-Practice-ID':str(uuid.uuid4())}
    assert c.get('/').status_code==200
    assert len(c.get('/api/problems').json())==50
    assert 'hidden' not in c.get('/api/problems/two-sum').json()
    assert 'solution' not in c.get('/api/problems/two-sum').json()
    assert c.get('/api/problems/no-such-problem').status_code==404
    assert c.get('/api/progress').status_code==400
    assert c.get('/api/progress',headers=h).json()['solved']==[]
    assert c.post('/api/review/i001',headers=h).status_code==200
    assert c.get('/api/progress',headers=h).json()['reviewed']==['i001']
    p=PROMPTS[0]; r=c.post('/api/prompts/'+p['id']+'/evaluate',json={'prompt':p['sample']}).json()
    assert r['passed']==r['total']
    assert c.get('/api/interviews/i001').json()['answer']
    assert len(c.get('/api/cases').json())==len(CASES)
    def fake(code,tests,hidden=False):
        return {'verdict':'Accepted','passed':len(tests),'total':len(tests),'runtime_ms':1}
    monkeypatch.setattr(main,'run_code',fake)
    assert c.post('/api/problems/two-sum/run',headers=h,json={'code':'def solve(a,b): return []','submit':True}).json()['verdict']=='Accepted'
    assert c.get('/api/progress',headers=h).json()['solved']==['two-sum']
    assert c.get('/api/progress',headers={'X-Practice-ID':str(uuid.uuid4())}).json()['solved']==[]

@pytest.mark.parametrize('p',PROMPTS,ids=[p['id'] for p in PROMPTS])
def test_prompt_sample(p):
    client=TestClient(main.app)
    r=client.post('/api/prompts/'+p['id']+'/evaluate',json={'prompt':p['sample']}).json()
    assert r['passed']==r['total'],r
