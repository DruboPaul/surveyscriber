"""
Database Models for Extraction History

SQLite-compatible models for storing extraction history.
Works with PostgreSQL/MySQL when external database URL is configured.
"""

from sqlalchemy import Column, String, Integer, Text, DateTime, Boolean
from sqlalchemy.sql import func
import json

from backend.app.db.database import Base


class Batch(Base):
    """Represents a batch of images processed together."""
    __tablename__ = "batches"

    id = Column(String(36), primary_key=True)  # UUID
    total_files = Column(Integer, default=0)
    processed_files = Column(Integer, default=0)
    status = Column(String(20), default="processing")  # processing, completed, error
    custom_filename = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)


class Document(Base):
    """Represents a single extracted document/image."""
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String(36), index=True)  # Reference to batch
    filename = Column(String(255))
    extracted_data_json = Column(Text)  # JSON stored as text for SQLite compatibility
    status = Column(String(20), default="success")  # success, error
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    @property
    def extracted_data(self) -> dict:
        """Get extracted data as dict."""
        if self.extracted_data_json:
            try:
                return json.loads(self.extracted_data_json)
            except json.JSONDecodeError:
                return {}
        return {}
    
    @extracted_data.setter
    def extracted_data(self, value: dict):
        """Set extracted data from dict."""
        self.extracted_data_json = json.dumps(value) if value else None


class ExtractionHistory(Base):
    """Summary record for quick history lookup."""
    __tablename__ = "extraction_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String(36), unique=True, index=True)
    total_images = Column(Integer, default=0)
    successful_extractions = Column(Integer, default=0)
    failed_extractions = Column(Integer, default=0)
    output_filename = Column(String(255), nullable=True)
    excel_path = Column(Text, nullable=True)
    csv_path = Column(Text, nullable=True)
    schema_fields = Column(Text, nullable=True)  # JSON list of field names
    created_at = Column(DateTime, server_default=func.now())
    
    @property
    def schema(self) -> list:
        """Get schema fields as list."""
        if self.schema_fields:
            try:
                return json.loads(self.schema_fields)
            except json.JSONDecodeError:
                return []
        return []
    
    @schema.setter
    def schema(self, value: list):
        """Set schema fields from list."""
        self.schema_fields = json.dumps(value) if value else None
