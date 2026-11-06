from datetime import datetime
from uuid import UUID

from typing import Dict, Optional, Literal

from pydantic import BaseModel, ConfigDict, Field


SourceType = Literal["webcam", "mjpeg", "rtsp"]


class CameraCreate(BaseModel):
    camera_id: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=150)
    location: Optional[str] = Field(default=None, max_length=255)

    source_type: SourceType
    source_uri: str = Field(min_length=1)

    enabled: bool = True
    settings: Dict = Field(default_factory=dict)


class CameraUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    location: Optional[str] = Field(default=None, max_length=255)

    source_type: Optional[SourceType] = None
    source_uri: Optional[str] = None

    enabled: Optional[bool] = None
    settings: Optional[Dict] = None


class CameraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    camera_id: str
    name: str
    location: Optional[str]

    source_type: str
    enabled: bool
    settings: Dict

    created_at: datetime
    updated_at: datetime