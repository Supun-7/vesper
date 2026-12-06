"""
FastAPI application entry point.

Run with:
    uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, status as http_status
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agents.query_agent import answer_question
from app.agents.forecasting_agent import forecast_question
from app.agents.orchestrator import route_question
from app.services.status_service import get_data_status
from app.services.sync_jobs import create_manual_sync_job, get_job, list_jobs
from app.services.auth_service import authenticate, create_access_token, ensure_demo_users
from app.security import get_current_user, require_admin
from app.schemas.auth import AuthenticatedUser, LoginRequest, TokenResponse
from app.schemas.sync import SyncJobResponse


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Ensure local demo users exist whenever the API starts."""
    ensure_demo_users()
    yield


app = FastAPI(
    title="Vesper API",
    description="AI layer for legacy ERP systems",
    lifespan=lifespan,
)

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


@app.post("/auth/login", response_model=TokenResponse)
def login(request: LoginRequest):
    """Verify local credentials and issue a short-lived JWT access token."""
    user = authenticate(request.email, request.password)
    if not user:
        raise HTTPException(
            status_code=http_status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    return {"access_token": create_access_token(user), "user": user}


@app.get("/auth/me", response_model=AuthenticatedUser)
def current_user(user=Depends(get_current_user)):
    """Return the logged-in user represented by the submitted JWT."""
    return user


@app.get("/status")
def status(user=Depends(get_current_user)):
    """Operational status for the latest ERP data sync and canonical data."""
    return get_data_status()


@app.post("/sync", response_model=SyncJobResponse, status_code=http_status.HTTP_202_ACCEPTED)
def request_sync(admin=Depends(require_admin)):
    """Queue one manual ERP synchronization job.

    A worker will execute queued jobs in the next development step. Returning
    202 means the request was accepted for asynchronous processing, not that
    the ERP data has already been refreshed.
    """
    job, created = create_manual_sync_job(admin["email"])
    if not created:
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail={
                "message": "A synchronization job is already active.",
                "job": jsonable_encoder(job),
            },
        )
    return job


@app.get("/sync/jobs", response_model=list[SyncJobResponse])
def recent_sync_jobs(limit: int = Query(default=20, ge=1, le=100), admin=Depends(require_admin)):
    """Return recent synchronization jobs for an operations dashboard."""
    return list_jobs(limit)


@app.get("/sync/jobs/{job_id}", response_model=SyncJobResponse)
def sync_job(job_id: str, admin=Depends(require_admin)):
    """Return the latest state of a particular synchronization job."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Sync job not found.")
    return job


@app.post("/ask")
def ask(request: AskRequest, user=Depends(get_current_user)):
    """Single entry point — the orchestrator decides which agent handles this."""
    return route_question(request.question)


@app.post("/forecast")
def forecast(request: AskRequest, user=Depends(get_current_user)):
    """Direct access to the Forecasting Agent, bypassing the orchestrator (for testing)."""
    return forecast_question(request.question)
