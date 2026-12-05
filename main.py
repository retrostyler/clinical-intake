"""Local-only synthetic intake demo. No external AI APIs or patient log storage."""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets
from threading import RLock
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from intake import Interview, NOTICE

SESSION_TTL=timedelta(minutes=30)
MAX_SESSIONS=100
sessions={}
lock=RLock()
cookie_name="intake_session"

@asynccontextmanager
async def lifespan(app):
    yield
    with lock: sessions.clear()

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

@app.middleware("http")
async def privacy_headers(request: Request, call_next):
    host=request.headers.get("host","")
    # Loopback only. Browser requests must remain on the same origin.
    if host not in {"127.0.0.1:8000","localhost:8000","testserver"}:
        return Response(status_code=403)
    if request.method not in ("GET","HEAD"):
        origin=request.headers.get("origin")
        if origin not in {"http://"+host}:
            return Response(status_code=403)
    response=await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response

class StartRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    synthetic_only: bool

class ChatRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    text: str=Field(min_length=1,max_length=1000)

def prune():
    cutoff=datetime.now(timezone.utc)-SESSION_TTL
    for key in list(sessions):
        if sessions[key].created<cutoff: del sessions[key]

def current(request):
    prune()
    sid=request.cookies.get(cookie_name)
    if not sid or sid not in sessions: raise HTTPException(404,"No active demo session")
    return sessions[sid]

@app.post("/start")
def start(req: StartRequest, request: Request, response: Response):
    if not req.synthetic_only: raise HTTPException(400,"Use fictional information only")
    with lock:
        prune()
        sessions.pop(request.cookies.get(cookie_name),None)
        if len(sessions)>=MAX_SESSIONS: raise HTTPException(503,"Too many demo sessions")
        sid=secrets.token_urlsafe(32)
        session=Interview()
        sessions[sid]=session
        response.set_cookie(cookie_name,sid,httponly=True,samesite="strict",max_age=1800,path="/")
        return {"question":session.question(),"status":session.status,"notice":NOTICE}

@app.post("/respond")
def respond(req: ChatRequest,request: Request):
    with lock:
        session=current(request)
        try: q=session.submit(req.text)
        except ValueError as exc: raise HTTPException(409,str(exc)) from exc
        return {"question":q,"status":session.status}

@app.post("/stop")
def stop(request: Request):
    with lock:
        session=current(request)
        return {"message":session.stop_for_help(),"status":session.status}

@app.get("/brief")
def brief(request: Request):
    with lock:
        session=current(request)
        try: return session.brief()
        except ValueError as exc: raise HTTPException(409,str(exc)) from exc

@app.post("/delete")
def delete(request: Request,response: Response):
    with lock: sessions.pop(request.cookies.get(cookie_name),None)
    response.delete_cookie(cookie_name,path="/")
    return {"deleted":True}

app.mount("/",StaticFiles(directory=str(Path(__file__).parent/"static"),html=True),name="static")
