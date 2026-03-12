"""
User Service - Microservice with Database per Service Pattern

This service manages user accounts and profiles independently
with its own PostgreSQL database instance.
"""

import logging
from typing import List, Optional
from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Query, Header
from sqlalchemy.orm import Session

from user_service.models import (
    UserDB, ProfileDB, AuditLogDB,
    User, UserCreate, UserUpdate,
    Profile, ProfileCreate, ProfileUpdate,
    UserWithProfile, AuditLog
)
from user_service.database import (
    init_database, get_db_session, Database, Repository
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="User Service",
    description="Microservice for managing users (Database per Service Pattern)",
    version="1.0.0"
)

# Database initialization
db: Optional[Database] = None


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    global db
    db = init_database("postgresql://postgres:postgres@localhost:5432/user_service")
    logger.info("User Service started")


@app.on_event("shutdown")
async def shutdown_event():
    """Close database on shutdown"""
    if db:
        db.close()
    logger.info("User Service stopped")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_healthy = db.health_check() if db else False

    return {
        "status": "healthy",
        "service": "user-service",
        "database": "healthy" if db_healthy else "unhealthy",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# User endpoints

@app.get("/users", response_model=List[User])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    is_active: Optional[bool] = None,
    session: Session = Depends(get_db_session)
):
    """List all users"""
    query = session.query(UserDB)

    if is_active is not None:
        query = query.filter(UserDB.is_active == is_active)

    users = query.offset(skip).limit(limit).all()
    return users


@app.get("/users/{user_id}", response_model=UserWithProfile)
async def get_user(
    user_id: int,
    session: Session = Depends(get_db_session)
):
    """Get user by ID"""
    user = session.query(UserDB).filter(UserDB.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get user profile
    profile = session.query(ProfileDB).filter(
        ProfileDB.user_id == user_id
    ).first()

    return {
        **user.to_dict(),
        "profile": profile.to_dict() if profile else None
    }


@app.post("/users", response_model=User, status_code=201)
async def create_user(
    user: UserCreate,
    session: Session = Depends(get_db_session),
    x_request_id: Optional[str] = Header(None)
):
    """Create a new user"""

    # Check if user already exists
    existing = session.query(UserDB).filter(UserDB.email == user.email).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="User with this email already exists"
        )

    # Hash password (simplified - use proper hashing in production)
    password_hash = f"hashed_{user.password}"

    # Create user
    db_user = UserDB(
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        password_hash=password_hash
    )

    session.add(db_user)
    session.commit()
    session.refresh(db_user)

    # Log action
    audit = AuditLogDB(
        user_id=db_user.id,
        action="create",
        resource="user",
        resource_id=db_user.id,
        details="User account created"
    )
    session.add(audit)
    session.commit()

    logger.info(f"Created user: {db_user.email} (ID: {db_user.id})")

    return db_user


@app.put("/users/{user_id}", response_model=User)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    session: Session = Depends(get_db_session)
):
    """Update a user"""

    db_user = session.query(UserDB).filter(UserDB.id == user_id).first()

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    # Update fields
    update_data = user_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_user, field, value)

    session.commit()
    session.refresh(db_user)

    logger.info(f"Updated user: {db_user.email}")

    return db_user


@app.delete("/users/{user_id}", status_code=204)
async def delete_user(
    user_id: int,
    session: Session = Depends(get_db_session)
):
    """Delete a user"""

    db_user = session.query(UserDB).filter(UserDB.id == user_id).first()

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    session.delete(db_user)
    session.commit()

    logger.info(f"Deleted user: {db_user.email}")


# Profile endpoints

@app.get("/users/{user_id}/profile", response_model=Profile)
async def get_profile(
    user_id: int,
    session: Session = Depends(get_db_session)
):
    """Get user profile"""

    profile = session.query(ProfileDB).filter(
        ProfileDB.user_id == user_id
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    return profile


@app.post("/users/{user_id}/profile", response_model=Profile, status_code=201)
async def create_profile(
    user_id: int,
    profile: ProfileCreate,
    session: Session = Depends(get_db_session)
):
    """Create user profile"""

    # Verify user exists
    user = session.query(UserDB).filter(UserDB.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check if profile already exists
    existing = session.query(ProfileDB).filter(
        ProfileDB.user_id == user_id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Profile already exists")

    # Create profile
    db_profile = ProfileDB(
        user_id=user_id,
        **profile.dict()
    )

    session.add(db_profile)
    session.commit()
    session.refresh(db_profile)

    logger.info(f"Created profile for user: {user_id}")

    return db_profile


@app.put("/users/{user_id}/profile", response_model=Profile)
async def update_profile(
    user_id: int,
    profile_update: ProfileUpdate,
    session: Session = Depends(get_db_session)
):
    """Update user profile"""

    profile = session.query(ProfileDB).filter(
        ProfileDB.user_id == user_id
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Update fields
    update_data = profile_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    session.commit()
    session.refresh(profile)

    logger.info(f"Updated profile for user: {user_id}")

    return profile


# Audit log endpoints

@app.get("/audit-logs", response_model=List[AuditLog])
async def list_audit_logs(
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    session: Session = Depends(get_db_session)
):
    """List audit logs"""

    query = session.query(AuditLogDB)

    if user_id:
        query = query.filter(AuditLogDB.user_id == user_id)

    if action:
        query = query.filter(AuditLogDB.action == action)

    logs = query.order_by(AuditLogDB.timestamp.desc()).offset(skip).limit(limit).all()

    return logs


@app.get("/users/{user_id}/audit-logs", response_model=List[AuditLog])
async def get_user_audit_logs(
    user_id: int,
    session: Session = Depends(get_db_session)
):
    """Get audit logs for a user"""

    logs = session.query(AuditLogDB).filter(
        AuditLogDB.user_id == user_id
    ).order_by(AuditLogDB.timestamp.desc()).all()

    return logs


# Statistics endpoint

@app.get("/stats")
async def get_stats(session: Session = Depends(get_db_session)):
    """Get service statistics"""

    total_users = session.query(UserDB).count()
    active_users = session.query(UserDB).filter(UserDB.is_active == True).count()
    total_profiles = session.query(ProfileDB).count()
    total_audits = session.query(AuditLogDB).count()

    return {
        "service": "user-service",
        "total_users": total_users,
        "active_users": active_users,
        "total_profiles": total_profiles,
        "total_audit_logs": total_audits
    }


if __name__ == "__main__":
    import uvicorn

    print("Starting User Service")
    print("=" * 50)
    print("Service: User Management")
    print("Database: PostgreSQL (user_service)")
    print("API Docs: http://localhost:8001/docs")
    print("=" * 50)

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )
