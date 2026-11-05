import uuid
from typing import Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Camera(Base):
    __tablename__ = "cameras"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    camera_id: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255))

    source_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    source_uri: Mapped[str] = mapped_column(Text, nullable=False)

    enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    # Flexible runtime configuration:
    # resolution, FPS, confidence, tracker, classes, etc.
    settings: Mapped[dict] = mapped_column(
        JSONB, default=dict, nullable=False
    )

    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    zones = relationship(
        "CameraZone",
        back_populates="camera",
        cascade="all, delete-orphan",
    )

    sessions = relationship(
        "CameraSession",
        back_populates="camera",
    )


class CameraZone(Base):
    __tablename__ = "camera_zones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    camera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cameras.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    zone_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # Normalized polygon points: [[0.1, 0.2], [0.8, 0.2], ...]
    polygon: Mapped[list] = mapped_column(
        JSONB, nullable=False
    )

    config_version: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    camera = relationship("Camera", back_populates="zones")
    versions = relationship(
        "CameraZoneVersion",
        back_populates="zone",
        cascade="all, delete-orphan",
        order_by="CameraZoneVersion.version_number",
    )


class CameraSession(Base):
    __tablename__ = "camera_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    camera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cameras.id"),
        nullable=False,
        index=True,
    )

    started_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    ended_at: Mapped[Optional[object]] = mapped_column(
        DateTime(timezone=True)
    )

    status: Mapped[str] = mapped_column(
        String(30), default="running", nullable=False
    )

    camera = relationship("Camera", back_populates="sessions")
    
    

class CameraZoneVersion(Base):
    __tablename__ = "camera_zone_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    zone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("camera_zones.id", ondelete="CASCADE"),
        nullable=False,
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    polygon: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
    )

    zone_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    settings: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "zone_id",
            "version_number",
            name="uq_camera_zone_version",
        ),
    )

    zone = relationship(
        "CameraZone",
        back_populates="versions",
    )