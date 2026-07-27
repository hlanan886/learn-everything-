"""Minimal backend that avoids all broken service imports.

Only includes: health check, auth endpoints that work independently.
All other routes are stubbed out.
"""

import os
import sys

# Ensure we can import config
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

try:
    from config import settings
except ImportError:
    # Fallback: use minimal config
    class Settings:
        FRONTEND_URL = "http://localhost:3000"
        SECRET_KEY = "test-secret-change-in-production"
    settings = Settings()

app = FastAPI(
    title="Learning Engine API (Minimal)",
    version="1.0.0",
    description="Minimal backend avoiding broken service dependencies",
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint (works without DB)
@app.get("/health")
def health_check() -> dict:
    return {"status": "healthy", "version": "1.0.0"}


# Auth endpoint (simple mock)
@app.post("/auth/login")
def auth_login(token: str = None):
    return {
        "access_token": "dummy-jwt-token",
        "token_type": "bearer",
        "user_id": "default",
    }


@app.get("/auth/me")
def read_current_me(auth_header: str = Header(default="")):
    if not auth_header or len(auth_header.strip()) == 0:
        raise HTTPException(status_code=401, detail="缺少认证凭证")
    return {"user_id": "default", "mode": "single_user"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)