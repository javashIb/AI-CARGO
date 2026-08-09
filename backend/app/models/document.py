"""Uploaded identity and vehicle paperwork.

Rows here hold a URL, never the bytes. The file itself lives in blob storage and
is uploaded directly from the device — a serverless function has neither the
memory nor the time budget to proxy a 5 MB photo of a tech passport.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import DocumentKind, pg_enum


class Document(UUIDMixin, CreatedAtMixin, Base):
    """One uploaded file belonging to a user, optionally about one of their trucks.

    `vehicle_id` is nullable because a driver's licence belongs to the person,
    not to any particular truck, while a tech passport belongs to the truck.
    Keeping both in one table means the admin reviewer reads a single list.
    """

    __tablename__ = "documents"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="CASCADE")
    )
    kind: Mapped[DocumentKind] = mapped_column(
        pg_enum(DocumentKind, "document_kind"), nullable=False
    )
    url: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[str] = mapped_column(String(80), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        Index("idx_doc_owner", "owner_id", "kind"),
        Index("idx_doc_vehicle", "vehicle_id", "kind"),
        # One live document per slot: re-uploading a rejected scan replaces it
        # rather than leaving the reviewer to guess which of two is current.
        Index(
            "idx_doc_vehicle_slot",
            "vehicle_id",
            "kind",
            unique=True,
            postgresql_where=text("vehicle_id IS NOT NULL"),
        ),
    )

    def __repr__(self) -> str:
        return f"<Document {self.kind} owner={self.owner_id}>"
