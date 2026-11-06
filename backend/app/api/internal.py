import hmac
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel

from app.core.config import CAMERA_ENGINE_API_KEY
from app.core.database import get_db
from app.models.camera import Camera, CameraSession

router = APIRouter(
    prefix="/internal/v1",
    tags=["Internal"],
)

class SessionStartRequest(BaseModel):
    session_id: UUID

def verify_engine_key(
    x_engine_api_key: Optional[str] = Header(
        default=None,
        alias="X-Engine-API-Key",
    ),
):
    if not x_engine_api_key or not hmac.compare_digest(
        x_engine_api_key,
        CAMERA_ENGINE_API_KEY,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing engine API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
@router.get(
    "/cameras",
    dependencies=[Depends(verify_engine_key)],
)
def get_engine_cameras(db: Session = Depends(get_db)):
    query = (
        select(Camera)
        .where(Camera.enabled.is_(True))
        .order_by(Camera.created_at.asc())
    )

    cameras = db.execute(query).scalars().all()

    return [
        {
            "id": str(camera.id),
            "camera_id": camera.camera_id,
            "name": camera.name,
            "location": camera.location,
            "source_type": camera.source_type,
            "source_uri": camera.source_uri,
            "settings": camera.settings,
        }
        for camera in cameras
    ]
    
    

@router.post(
    "/cameras/{camera_uuid}/sessions",
    dependencies=[Depends(verify_engine_key)],
)
def start_camera_session(
    camera_uuid: UUID,
    payload: SessionStartRequest,
    db: Session = Depends(get_db),
):
    # Lock the camera row to serialize session creation.
    camera = db.execute(
        select(Camera)
        .where(Camera.id == camera_uuid)
        .with_for_update()
    ).scalar_one_or_none()

    if camera is None:
        raise HTTPException(
            status_code=404,
            detail="Camera not found",
        )

    if not camera.enabled:
        raise HTTPException(
            status_code=409,
            detail="Camera is disabled",
        )

    # Idempotency: return the existing session if this
    # session UUID has already been registered.
    existing = db.get(CameraSession, payload.session_id)

    if existing is not None:
        if existing.camera_id != camera.id:
            raise HTTPException(
                status_code=409,
                detail="Session ID belongs to another camera",
            )

        return {
            "session_id": str(existing.id),
            "camera_id": str(existing.camera_id),
            "status": existing.status,
            "started_at": existing.started_at,
            "ended_at": existing.ended_at,
        }

    # Close any orphaned running sessions.
    previous_sessions = db.execute(
        select(CameraSession)
        .where(
            CameraSession.camera_id == camera.id,
            CameraSession.status == "running",
        )
        .with_for_update()
    ).scalars().all()

    now = datetime.now(timezone.utc)

    for previous in previous_sessions:
        previous.status = "interrupted"
        previous.ended_at = now

    # Create new session.
    session = CameraSession(
        id=payload.session_id,
        camera_id=camera.id,
        status="running",
    )

    db.add(session)

    try:
        db.commit()
        db.refresh(session)
    except Exception:
        db.rollback()
        raise

    return {
        "session_id": str(session.id),
        "camera_id": str(session.camera_id),
        "status": session.status,
        "started_at": session.started_at,
        "ended_at": session.ended_at,
    }


@router.post(
    "/sessions/{session_uuid}/close",
    dependencies=[Depends(verify_engine_key)],
)
def close_camera_session(
    session_uuid: UUID,
    db: Session = Depends(get_db),
):
    session = db.execute(
        select(CameraSession)
        .where(CameraSession.id == session_uuid)
        .with_for_update()
    ).scalar_one_or_none()

    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Camera session not found",
        )

    # Closing an already closed session is safe.
    if session.status == "running":
        session.status = "ended"
        session.ended_at = datetime.now(timezone.utc)

        try:
            db.commit()
            db.refresh(session)
        except Exception:
            db.rollback()
            raise

    return {
        "session_id": str(session.id),
        "camera_id": str(session.camera_id),
        "status": session.status,
        "started_at": session.started_at,
        "ended_at": session.ended_at,
    }
