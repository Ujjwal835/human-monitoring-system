from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.camera import CameraCreate, CameraUpdate, CameraResponse
from app.services import camera_service

router = APIRouter(
    prefix="/api/v1/cameras",
    tags=["Cameras"],
)


@router.post(
    "",
    response_model=CameraResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_camera(
    camera_data: CameraCreate,
    db: Session = Depends(get_db),
):
    try:
        return camera_service.create_camera(db, camera_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Camera registration conflicts with an existing record",
        )


@router.get("", response_model=list[CameraResponse])
def list_cameras(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    enabled: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    return camera_service.get_cameras(
        db,
        skip=skip,
        limit=limit,
        enabled=enabled,
    )


@router.get("/{camera_uuid}", response_model=CameraResponse)
def retrieve_camera(
    camera_uuid: UUID,
    db: Session = Depends(get_db),
):
    camera = camera_service.get_camera_by_id(db, camera_uuid)

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )

    return camera


@router.patch("/{camera_uuid}", response_model=CameraResponse)
def modify_camera(
    camera_uuid: UUID,
    camera_data: CameraUpdate,
    db: Session = Depends(get_db),
):
    camera = camera_service.get_camera_by_id(db, camera_uuid)

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )

    try:
        return camera_service.update_camera(db, camera, camera_data)
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Camera update conflicts with an existing record",
        )


@router.delete("/{camera_uuid}", response_model=CameraResponse)
def deactivate_camera(
    camera_uuid: UUID,
    db: Session = Depends(get_db),
):
    camera = camera_service.get_camera_by_id(db, camera_uuid)

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )

    return camera_service.disable_camera(db, camera)