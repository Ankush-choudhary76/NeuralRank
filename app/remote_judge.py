"""Judge0 CE adapter. Never execute untrusted code in the web process."""
import base64
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse
import httpx

RUNNER=(Path(__file__).resolve().parents[1]/"judge"/"runner.py").read_text()

def config():
    base=os.getenv("JUDGE0_URL","").strip().rstrip("/")
    parsed=urlparse(base)
    if not base or parsed.scheme not in ("https","http") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        return None
    if os.getenv("NR_PUBLIC","0")=="1" and parsed.scheme!="https":
        return None
    try: language=int(os.getenv("JUDGE0_LANGUAGE_ID","71"))
    except ValueError:return None
    if language<=0:return None
    headers={"Accept":"application/json"}
    key=os.getenv("JUDGE0_API_KEY","")
    if key:
        name=os.getenv("JUDGE0_AUTH_HEADER","X-Auth-Token")
        if not re.fullmatch(r"[A-Za-z0-9-]+",name):return None
        headers[name]=key
    host=os.getenv("JUDGE0_RAPIDAPI_HOST","")
    if host:headers["X-RapidAPI-Host"]=host
    return base,language,headers

def request_json(client,method,url,**kwargs):
    with client.stream(method,url,**kwargs) as r:
        r.raise_for_status()
        data=bytearray()
        for part in r.iter_bytes():
            data.extend(part)
            if len(data)>700_000:raise ValueError("Judge response exceeded limit")
        obj=json.loads(data)
        if not isinstance(obj,dict):raise ValueError("Invalid judge response")
        return obj

def b64(s):return base64.b64encode(s.encode()).decode()
def decode(s):
    if not isinstance(s,str):raise ValueError("No judge stdout")
    return base64.b64decode(s,validate=True).decode()

def execute(code,tests,hidden,equal):
    c=config()
    if not c:return {"verdict":"Judge unavailable","message":"Remote code execution is not configured by the site administrator.","passed":0,"total":len(tests)}
    base,language,headers=c
    payload={"code":code,"inputs":[t["args"] for t in tests]}
    start=time.monotonic()
    def result(verdict,message=None):
        out={"verdict":verdict,"passed":0,"total":len(tests)}
        if message:out["message"]=message
        return out
    try:
        with httpx.Client(headers=headers,timeout=httpx.Timeout(5,connect=4),follow_redirects=False) as client:
            job=request_json(client,"POST",base+"/submissions",params={"base64_encoded":"true","wait":"false"},json={
                "source_code":b64(RUNNER),"stdin":b64(json.dumps(payload)),"language_id":language,
                "cpu_time_limit":3,"wall_time_limit":8,"memory_limit":131072,"max_file_size":512,"max_processes_and_or_threads":16,"enable_network":False
            })
            token=job.get("token","")
            if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9-]{8,128}",token):
                return result("Judge unavailable","Remote judge did not accept the submission.")
            while time.monotonic()-start<22:
                state=request_json(client,"GET",base+"/submissions/"+token,params={"base64_encoded":"true","fields":"status,stdout"})
                status=state.get("status",{}).get("id")
                if status in (1,2):time.sleep(0.8);continue
                if status==5:return result("Time limit exceeded")
                if status in (13,14):return result("Judge unavailable","Remote execution service encountered an error.")
                if status!=3:return result("Runtime error","Remote worker exited before returning a valid result.")
                output=json.loads(decode(state.get("stdout")))
                if output.get("error"):
                    return result("Runtime error","Code raised an exception." if hidden else str(output["error"])[:250])
                rows=output.get("results")
                if not isinstance(rows,list) or len(rows)!=len(tests):raise ValueError("Invalid test result")
                detail=[]
                for i,(row,t) in enumerate(zip(rows,tests)):
                    if not isinstance(row,dict):raise ValueError("Invalid test result")
                    ok="value" in row and equal(row["value"],t["expected"])
                    item={"case":i+1,"passed":ok}
                    if not hidden:item.update(input=t["args"],expected=t["expected"],actual=row.get("value"),error=str(row.get("error",""))[:250])
                    detail.append(item)
                passed=sum(x["passed"] for x in detail)
                return {"verdict":"Accepted" if passed==len(tests) else "Wrong answer","passed":passed,"total":len(tests),"cases":detail,"runtime_ms":round((time.monotonic()-start)*1000,2)}
            return result("Judge busy","Execution did not complete before the polling deadline; try again later.")
    except (httpx.HTTPError,ValueError,TypeError,AttributeError,KeyError):
        return result("Judge unavailable","Remote judge unavailable, rejected the request, or reached its quota.")
