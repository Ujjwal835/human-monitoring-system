import hmac
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import CAMERA_ENGINE_API_KEY
from app.core.database import get_db
from app.models.camera import Camera

router = APIRouter(
    prefix="/internal/v1",
    tags=["Internal"],
)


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