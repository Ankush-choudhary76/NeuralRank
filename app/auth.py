"""Local password accounts with server-side, revocable sessions."""
import hashlib
import hmac
import os
import re
import secrets
import time
import uuid
from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field
from . import database

COOKIE = "nr_session"
SESSION_TTL = 60 * 60 * 24 * 7
INVITE_CODE = os.getenv("NR_INVITE_CODE", "")
DUMMY_HASH = "0" * 32 + ":" + "0" * 128

class Credentials(BaseModel):
    username: str = Field(min_length=3,max_length=32)
    password: str = Field(min_length=10,max_length=128)
    invite: str = Field(default="",max_length=256)

def username(value):
    result = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,31}", result):
        raise HTTPException(400,"Use 3–32 letters, numbers, underscores or hyphens.")
    return result

def password_hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(),salt=salt,n=2**15,r=8,p=1,dklen=64,maxmem=64*1024*1024)
    return salt.hex()+":"+key.hex()

def check_password(password, stored):
    salt,_ = stored.split(":",1)
    return hmac.compare_digest(password_hash(password,bytes.fromhex(salt)),stored)

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def rate_limit(req, name, action, db):
    ip = req.client.host if req.client else "unknown"
    now=int(time.time())
    # Independent account/IP and global limits; apply before expensive scrypt.
    limits=[(f"auth:{action}:ip:{digest(ip)}",15),(f"auth:{action}:name:{digest(name)}",8),(f"auth:{action}:global",120)]
    for scope, limit in limits:
        if not database.quota(db,scope,now//600,limit):
            return False
    db.execute("DELETE FROM quotas WHERE scope LIKE 'auth:%' AND bucket < ?", (now//600-144,))
    return True

def current_user(req, db):
    token=req.cookies.get(COOKIE)
    if not token or len(token)>128:return None
    row=db.execute("SELECT u.id,u.username FROM sessions s JOIN users u ON u.id=s.user_id WHERE token_hash=? AND expires>?",(digest(token),int(time.time()))).fetchone()
    return dict(row) if row else None

def issue_session(response, db, user_id):
    token=secrets.token_urlsafe(32)
    now=int(time.time())
    db.execute("DELETE FROM sessions WHERE expires<=?",(now,))
    db.execute("INSERT INTO sessions(token_hash,user_id,expires) VALUES (?,?,?)",(digest(token),user_id,now+SESSION_TTL))
    response.set_cookie(COOKIE,token,max_age=SESSION_TTL,httponly=True,secure=database.PUBLIC,samesite="strict",path="/")

def register(req,response,body,db):
    name=username(body.username)
    if database.PUBLIC and INVITE_CODE and not hmac.compare_digest(body.invite.encode(),INVITE_CODE.encode()):
        raise HTTPException(403,"A valid invite code is required.")
    user_id=str(uuid.uuid4())
    hashed=password_hash(body.password)
    row=db.execute("INSERT INTO users(id,username,password_hash,created) VALUES (?,?,?,?) ON CONFLICT(username) DO NOTHING RETURNING id",(user_id,name,hashed,int(time.time()))).fetchone()
    if row is None:raise HTTPException(409,"Username unavailable.")
    issue_session(response,db,user_id)
    return {"id":user_id,"username":name}

def login(req,response,body,db):
    name=username(body.username)
    row=db.execute("SELECT id,username,password_hash FROM users WHERE username=?",(name,)).fetchone()
    valid=check_password(body.password,row["password_hash"] if row else DUMMY_HASH)
    if not row or not valid:raise HTTPException(401,"Invalid username or password.")
    old=req.cookies.get(COOKIE)
    if old:db.execute("DELETE FROM sessions WHERE token_hash=?",(digest(old),))
    issue_session(response,db,row["id"])
    return {"id":row["id"],"username":row["username"]}

def logout(req,response,db):
    token=req.cookies.get(COOKIE)
    if token:db.execute("DELETE FROM sessions WHERE token_hash=?",(digest(token),))
    response.delete_cookie(COOKIE,path="/",secure=database.PUBLIC,httponly=True,samesite="strict")
