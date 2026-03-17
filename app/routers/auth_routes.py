"""Basic authentication routes for student, teacher, and parent login."""
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta, UTC
import base64
import hashlib
import hmac
import json
import time
from app.db.session import get_db
from app.db import models
from app.config import settings
from sqlalchemy.orm import Session

router = APIRouter()
VALID_ROLES = {"student", "teacher", "parent"}


class LoginRequest(BaseModel):
    username: str
    password: str
    role: str  # "student", "teacher", or "parent"


class LoginResponse(BaseModel):
    success: bool
    message: str
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None
    token: Optional[str] = None


def _jwt_secret() -> str:
    # Keep a predictable local fallback for development if env var is unset.
    return settings.JWT_SECRET or "dev-jwt-secret-change-me"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("utf-8"))


def _issue_token(username: str, role: str, user_id: int | None) -> str:
    payload = {
        "sub": username,
        "role": role,
        "user_id": user_id,
        "exp": int((datetime.now(UTC) + timedelta(hours=24)).timestamp()),
    }
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(_jwt_secret().encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{signature}"


@router.post("/auth/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Basic login endpoint. In production, use proper JWT + password hashing.
    """
    role = (request.role or "").strip().lower()
    username = (request.username or "").strip()

    if not username or not request.password:
        raise HTTPException(status_code=400, detail="Username and password required")
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    # Scaffold: simplified login (in production use hashed passwords + persisted users)
    if role == "student":
        # Try to find or create student
        user = db.query(models.Student).filter(models.Student.name == username).first()
        if not user:
            user = models.Student(name=username, email=f"{username}@student.edu")
            db.add(user)
            db.commit()
            db.refresh(user)
        
        return LoginResponse(
            success=True,
            message="Student login successful",
            user_id=user.id,
            username=user.name,
            role="student",
            token=_issue_token(user.name, "student", user.id),
        )
    
    elif role == "teacher":
        # Teacher identity persistence is not modeled yet; issue JWT with role claims.
        return LoginResponse(
            success=True,
            message="Teacher login successful",
            user_id=None,
            username=username,
            role="teacher",
            token=_issue_token(username, "teacher", None),
        )
    
    elif role == "parent":
        # Parent identity persistence is not modeled yet; issue JWT with role claims.
        return LoginResponse(
            success=True,
            message="Parent login successful",
            user_id=None,
            username=username,
            role="parent",
            token=_issue_token(username, "parent", None),
        )


@router.post("/auth/signup", response_model=LoginResponse)
def signup(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Basic signup endpoint for new users.
    """
    role = (request.role or "").strip().lower()
    username = (request.username or "").strip()

    if not username or not request.password:
        raise HTTPException(status_code=400, detail="Username and password required")
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    if role == "student":
        # Check if student already exists
        existing = db.query(models.Student).filter(models.Student.name == username).first()
        if existing:
            raise HTTPException(status_code=400, detail="Student already registered")
        
        student = models.Student(
            name=username,
            email=f"{username}@student.edu"
        )
        db.add(student)
        db.commit()
        db.refresh(student)
        
        return LoginResponse(
            success=True,
            message="Student registered successfully",
            user_id=student.id,
            username=student.name,
            role="student",
            token=_issue_token(student.name, "student", student.id),
        )
    
    else:
        # Teacher/parent persistence is not modeled yet; issue a JWT token.
        return LoginResponse(
            success=True,
            message=f"{role.capitalize()} registered successfully",
            user_id=None,
            username=username,
            role=role,
            token=_issue_token(username, role, None),
        )


@router.post("/auth/logout")
def logout(token: Optional[str] = None):
    """Logout endpoint."""
    return {
        "status": "success",
        "message": "Logged out successfully"
    }


@router.get("/auth/verify")
def verify_token(token: Optional[str] = None, authorization: Optional[str] = Header(default=None)):
    """Verify if a token is valid."""
    if (not token) and authorization:
        parts = authorization.split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            token = parts[1].strip()

    if not token:
        raise HTTPException(status_code=401, detail="Token required")
    
    # Signed token verification
    try:
        payload_b64, signature = token.rsplit(".", 1)
        expected_signature = hmac.new(
            _jwt_secret().encode("utf-8"),
            payload_b64.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_signature):
            raise ValueError("Invalid signature")
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        exp = int(payload.get("exp", 0))
        if exp and time.time() > exp:
            raise ValueError("Token expired")
        return {
            "valid": True,
            "message": "Token is valid"
        }
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


__all__ = ["router"]
