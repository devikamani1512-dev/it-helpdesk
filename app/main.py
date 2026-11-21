import os, re, secrets, uuid
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Security, Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field
from sqlalchemy import select
from langgraph.types import Command

from app.agents.graph import agent
from app.db.database import init_db, save_incident, Session, Incident
from app.db.redis_client import add_message, get_history
from app.reports.generator import generate_report

load_dotenv()
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    raise RuntimeError("API_KEY missing in .env")

SID = r"^[A-Za-z0-9_-]{1,64}$"

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app = FastAPI(title="IT Helpdesk Agent", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
                   allow_methods=["GET", "POST"], allow_headers=["X-API-Key", "Content-Type"])
key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def auth(key: str = Security(key_header)):
    if not key or not secrets.compare_digest(key, API_KEY):
        raise HTTPException(401, "Invalid API key")

def redact(text: str) -> str:
    return re.sub(r"(?i)(password\s*(?:is|:|=)\s*)\S+", r"\1[REDACTED]", text)

class ChatIn(BaseModel):
    session_id: str = Field(pattern=SID)
    message: str = Field(min_length=1, max_length=1000)

class ApproveIn(BaseModel):
    session_id: str = Field(pattern=SID)
    run_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    approve: bool

def respond(r, sid, run_id):
    if "__interrupt__" in r:
        req = r["__interrupt__"][0].value
        return {"status": "approval_required", "run_id": run_id,
                "action": req["action"], "arg": req["arg"]}
    inc_id = save_incident(r)
    add_message(sid, "agent", r["answer"])
    return {"status": r["status"], "category": r["category"], "severity": r["severity"],
            "answer": r["answer"], "ticket_id": r.get("ticket_id"), "incident_id": inc_id}

@app.get("/")
def home():
    return {"message": "IT Helpdesk Agent running"}

@app.post("/chat", dependencies=[Depends(auth)])
def chat(body: ChatIn):
    msg = redact(body.message)
    add_message(body.session_id, "user", msg)
    run_id = uuid.uuid4().hex
    r = agent.invoke({"issue": msg}, {"configurable": {"thread_id": run_id}})
    return respond(r, body.session_id, run_id)

@app.post("/approve", dependencies=[Depends(auth)])
def approve(body: ApproveIn):
    cfg = {"configurable": {"thread_id": body.run_id}}
    if not agent.get_state(cfg).next:
        raise HTTPException(400, "No pending approval for this run")
    r = agent.invoke(Command(resume="yes" if body.approve else "no"), cfg)
    return respond(r, body.session_id, body.run_id)

@app.get("/incidents", dependencies=[Depends(auth)])
def incidents():
    with Session() as s:
        rows = s.scalars(select(Incident).order_by(Incident.id.desc()).limit(50)).all()
        return [{"id": i.id, "issue": i.issue, "category": i.category, "severity": i.severity,
                 "status": i.status, "ticket_id": i.ticket_id,
                 "created_at": i.created_at.isoformat()} for i in rows]

@app.get("/report/{incident_id}", dependencies=[Depends(auth)], response_class=PlainTextResponse)
def report(incident_id: int):
    try:
        return generate_report(incident_id).read_text(encoding="utf-8")
    except ValueError:
        raise HTTPException(404, "Incident not found")

@app.get("/history/{session_id}", dependencies=[Depends(auth)])
def history(session_id: str = Path(pattern=SID)):
    return get_history(session_id)