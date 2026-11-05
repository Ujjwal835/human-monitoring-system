import uuid
from typing import Optional
from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String
from app.core.database import Base


class CameraTracklet(Base):
    __tablename__ = "camera_tracklets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    camera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cameras.id"),
        nullable=False,
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("camera_sessions.id"),
        nullable=False,
    )

    local_track_id: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    first_seen_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    last_seen_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # Optional metadata such as detection count and bounding-box summary.
    attributes: Mapped[dict] = mapped_column(
        JSONB, default=dict, nullable=False
    )

    evidence_reference: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True
    )

    __table_args__ = (
        Index(
            "ix_tracklets_camera_first_seen",
            "camera_id",
            "first_seen_at",
        ),
        Index(
            "ix_tracklets_session_local_id",
            "session_id",
            "local_track_id",
            unique=True,
        ),
    )