from typing import Optional, List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.camera import Camera
from app.schemas.camera import CameraCreate, CameraUpdate


def create_camera(db: Session, camera_data: CameraCreate) -> Camera:
    existing_camera = db.execute(
        select(Camera).where(
            Camera.camera_id == camera_data.camera_id
        )
    ).scalar_one_or_none()

    if existing_camera:
        raise ValueError("Camera ID already exists")

    camera = Camera(**camera_data.model_dump())

    try:
        db.add(camera)
        db.commit()
        db.refresh(camera)
        return camera
    except Exception:
        db.rollback()
        raise


def get_cameras(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    enabled: Optional[bool] = None,
) -> List[Camera]:

    query = select(Camera).order_by(Camera.created_at.desc())

    if enabled is not None:
        query = query.where(Camera.enabled == enabled)

    query = query.offset(skip).limit(limit)

    return list(db.execute(query).scalars().all())


def get_camera_by_id(db: Session, camera_uuid: UUID) -> Optional[Camera]:
    return db.get(Camera, camera_uuid)


def update_camera(
    db: Session,
    camera: Camera,
    camera_data: CameraUpdate,
) -> Camera:

    updates = camera_data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(camera, field, value)

    try:
        db.commit()
        db.refresh(camera)
        return camera
    except Exception:
        db.rollback()
        raise


def disable_camera(db: Session, camera: Camera) -> Camera:
    camera.enabled = False

    try:
        db.commit()
        db.refresh(camera)
        return camera
    except Exception:
        db.rollback()
        raise