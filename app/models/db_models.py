"""SQLAlchemy models for persisting invoices."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, String, Text, Boolean
from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(String(36), primary_key=True, default=_uuid)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_hash = Column(String(64), nullable=True, index=True)  # SHA-256 for dedup
    status = Column(String(20), nullable=False, default="uploaded")
    # "uploaded" → "extracted" → "validated" → "reviewed" → "exported"

    # Denormalized summary fields for fast listing / search
    vendor_name = Column(String(255), nullable=True)
    vendor_gstin = Column(String(15), nullable=True, index=True)  # for dedup
    invoice_number = Column(String(100), nullable=True, index=True)  # for dedup
    invoice_date = Column(String(10), nullable=True)  # YYYY-MM-DD
    total_amount = Column(Float, nullable=True)
    is_valid = Column(Boolean, default=False)
    confidence_avg = Column(Float, nullable=True)

    # Full JSON blobs
    extracted_data = Column(Text, nullable=True)       # InvoiceData JSON
    validation_result = Column(Text, nullable=True)    # ValidationResult JSON
    confidence_scores = Column(Text, nullable=True)    # dict JSON

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime,
                        default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    def __repr__(self) -> str:
        return f"<Invoice {self.id[:8]}… {self.filename}>"
