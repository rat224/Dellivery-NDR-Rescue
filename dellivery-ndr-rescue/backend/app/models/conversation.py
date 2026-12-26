
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Integer,
    JSON,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = {"schema": "dellivery"}

    conversation_id: Mapped[str] = mapped_column(
        String(100),
        primary_key=True,
    )

    awb: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    pending_action: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
    )

    pending_slots: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    opted_out: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    closed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    reminder_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
