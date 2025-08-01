"""
File processing models for Airtable integration.
"""
from enum import Enum
from typing import Optional, Dict, Any, List
from uuid import uuid4
from datetime import datetime
from pydantic import BaseModel, Field


class FileType(str, Enum):
    """Supported file types."""
    CSV = "csv"
    PDF = "pdf"
    DOCX = "docx"


class ProcessingStatus(str, Enum):
    """File processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class FileUpload(BaseModel):
    """File upload model."""
    filename: str
    content_type: str
    size: int


class FileRecord(BaseModel):
    """File record in the system."""
    id: str = Field(default_factory=lambda: str(uuid4()))
    filename: str
    file_type: FileType
    content_type: str
    size: int
    status: ProcessingStatus = ProcessingStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class ProcessingResult(BaseModel):
    """Processing result model."""
    file_id: str
    status: ProcessingStatus
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    records_count: Optional[int] = None


class AirtableRecord(BaseModel):
    """Airtable-compatible record format."""
    fields: Dict[str, Any]


class FileData(BaseModel):
    """Extracted file data."""
    file_id: str
    filename: str
    file_type: FileType
    records: List[AirtableRecord]
    metadata: Dict[str, Any]