"""Container-only worker. Does not receive expected answers."""
import contextlib, json, os, sys, time

def normalize(value):
    if hasattr(value,'tolist'): return normalize(value.tolist())
    if isinstance(value,tuple): return [normalize(v) for v in value]
    if isinstance(value,list): return [normalize(v) for v in value]
    if isinstance(value,dict): return {str(k):normalize(v) for k,v in value.items()}
    if value is None or type(value) in (bool,int,float,str): return value
    raise TypeError('Return a JSON-compatible value')

def run(payload):
    rows=[]
    start=time.monotonic()
    try:
        with open(os.devnull,'w') as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            ns={}; exec(compile(payload['code'],'submission.py','exec'),ns)
            solve=ns.get('solve')
            if not callable(solve): raise ValueError('Define a function named solve')
            for args in payload['inputs']:
                try:
                    result=normalize(solve(*args))
                    # Bound encoded result, including nested lists.
                    if len(json.dumps(result,allow_nan=False))>65536: raise ValueError('Output too large')
                    rows.append({'value':result})
                except Exception as e: rows.append({'error':type(e).__name__+': '+str(e)[:200]})
    except Exception as e: return {'error':type(e).__name__+': '+str(e)[:200]}
    return {'results':rows,'runtime_ms':round((time.monotonic()-start)*1000,2)}

if __name__=='__main__':
    try: print(json.dumps(run(json.load(sys.stdin)),allow_nan=False))
    except Exception: print('{"error":"Invalid worker input or output"}')
