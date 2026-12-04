"""
FastAPI application entry point.

Run with:
    uvicorn app.main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agents.query_agent import answer_question
from app.agents.forecasting_agent import forecast_question
from app.agents.orchestrator import route_question
from app.services.status_service import get_data_status

app = FastAPI(title="Vesper API", description="AI layer for legacy ERP systems")

# Allow the local React dev server to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/status")
def status():
    """Operational status for the latest ERP data sync and canonical data."""
    return get_data_status()


@app.post("/ask")
def ask(request: AskRequest):
    """Single entry point — the orchestrator decides which agent handles this."""
    return route_question(request.question)


@app.post("/forecast")
def forecast(request: AskRequest):
    """Direct access to the Forecasting Agent, bypassing the orchestrator (for testing)."""
    return forecast_question(request.question)
