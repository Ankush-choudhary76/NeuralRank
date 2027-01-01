import json, math, os, shutil, subprocess, threading, uuid, time
from . import database, remote_judge

IMAGE=os.environ.get('NEURALRANK_JUDGE_IMAGE','neuralrank-judge:local')
SLOTS=threading.BoundedSemaphore(2)

def equal(a,b):
    if type(a) is bool or type(b) is bool: return type(a) is type(b) and a==b
    if type(a) in (int,float) and type(b) in (int,float):
        try: return math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-8)
        except (OverflowError,ValueError): return False
    if type(a) is list and type(b) is list: return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    if type(a) is dict and type(b) is dict: return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    return type(a) is type(b) and a==b

def local_available():
    if not shutil.which('docker'): return False
    try:
        return subprocess.run(['docker','image','inspect',IMAGE],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3).returncode==0
    except (OSError,subprocess.TimeoutExpired): return False

def local_run_code(code,tests,hidden=False):
    if not local_available(): return {'verdict':'Judge unavailable','message':'Start Docker and build the judge image: docker build -t neuralrank-judge:local judge','passed':0,'total':len(tests)}
    if not SLOTS.acquire(blocking=False): return {'verdict':'Judge busy','message':'Try again shortly.','passed':0,'total':len(tests)}
    name='nr-'+uuid.uuid4().hex
    command=['docker','run','--rm','--name',name,'--pull=never','-i','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--user=65534:65534','--pids-limit=32','--memory=256m','--memory-swap=256m','--cpus=0.75','--ulimit','nofile=64:64','--tmpfs','/tmp:rw,noexec,nosuid,size=16m',IMAGE]
    payload=json.dumps({'code':code,'inputs':[t['args'] for t in tests]})
    p=None
    try:
        # Read bounded output asynchronously; kill on excess output or timeout.
        p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        buf=bytearray(); over=threading.Event()
        def reader():
            while True:
                chunk=p.stdout.read(4096)
                if not chunk: break
                if len(buf)+len(chunk)>512000: over.set(); p.kill(); break
                buf.extend(chunk)
        thread=threading.Thread(target=reader,daemon=True); thread.start()
        def writer():
            try: p.stdin.write(payload.encode()); p.stdin.close()
            except (BrokenPipeError, OSError, ValueError): pass
        threading.Thread(target=writer,daemon=True).start()
        start=time.monotonic()
        p.wait(timeout=12); thread.join(timeout=2)
        elapsed=round((time.monotonic()-start)*1000,2)
        if over.is_set(): return {'verdict':'Output limit exceeded','passed':0,'total':len(tests)}
        if p.returncode!=0: return {'verdict':'Runtime error','message':'Worker stopped or resource limit exceeded.','passed':0,'total':len(tests)}
        result=json.loads(buf)
        if result.get('error'): return {'verdict':'Runtime error','message':str(result['error'])[:250],'passed':0,'total':len(tests)}
        rows=result.get('results',[])
        if len(rows)!=len(tests): raise ValueError('Invalid result count')
        detail=[]
        for i,(row,test) in enumerate(zip(rows,tests)):
            ok='value' in row and equal(row['value'],test['expected'])
            item={'case':i+1,'passed':ok}
            if not hidden: item.update(input=test['args'],expected=test['expected'],actual=row.get('value'),error=row.get('error'))
            detail.append(item)
        passed=sum(d['passed'] for d in detail)
        verdict='Accepted' if passed==len(tests) else 'Wrong answer'
        return {'verdict':verdict,'passed':passed,'total':len(tests),'cases':detail,'runtime_ms':elapsed}
    except subprocess.TimeoutExpired: return {'verdict':'Time limit exceeded','passed':0,'total':len(tests)}
    except (OSError,ValueError,TypeError,AttributeError,KeyError): return {'verdict':'Runtime error','message':'Invalid or unavailable worker response.','passed':0,'total':len(tests)}
    finally:
        if p is not None and p.poll() is None: p.kill(); p.wait()
        try: subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4)
        except (OSError,subprocess.TimeoutExpired): pass
        SLOTS.release()

def mode():
    return "Remote Judge0" if os.getenv("JUDGE0_URL") or database.PUBLIC else "Docker CPU judge"

def available():
    if mode()=="Remote Judge0":return remote_judge.config() is not None
    return local_available()

def run_code(code,tests,hidden=False):
    if mode()=="Remote Judge0":
        if not SLOTS.acquire(blocking=False):
            return {"verdict":"Judge busy","message":"Try again shortly.","passed":0,"total":len(tests)}
        try:return remote_judge.execute(code,tests,hidden,equal)
        finally:SLOTS.release()
    return local_run_code(code,tests,hidden)
