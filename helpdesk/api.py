from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .config import ROOT, EMPLOYEE_ID, GEMINI_API_KEY
from .retrieval import collection
from .agent import ask

@asynccontextmanager
async def lifespan(app):
    collection()  # Build the local policy vector index during startup.
    yield

app = FastAPI(title="Deskline Helpdesk Demo", lifespan=lifespan)

class Question(BaseModel):
    question: str = Field(min_length=1,max_length=600)
    confirm_ticket: bool = False

@app.get("/health")
async def health():
    return {"status":"ok","policy_count":collection().count(),"identity":EMPLOYEE_ID,
            "model_configured":bool(GEMINI_API_KEY),"demo":True}

@app.post("/api/ask")
async def query(body:Question, request: Request):
    # Browser clients served by this app are same-origin; no cross-origin writes.
    origin=request.headers.get("origin")
    if origin and origin!=str(request.base_url).rstrip("/"):
        raise HTTPException(403,"Cross-origin request rejected")
    return await ask(body.question,body.confirm_ticket)

app.mount("/",StaticFiles(directory=ROOT/"static",html=True),name="ui")
