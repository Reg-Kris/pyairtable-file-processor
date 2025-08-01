"""
File utility functions.
"""
import os
from pathlib import Path
from typing import Optional
from models import FileType


def get_file_type(filename: str) -> Optional[FileType]:
    """Get file type from filename."""
    ext = Path(filename).suffix.lower()
    mapping = {
        ".csv": FileType.CSV,
        ".pdf": FileType.PDF,
        ".docx": FileType.DOCX,
    }
    return mapping.get(ext)


def is_supported_file(filename: str) -> bool:
    """Check if file type is supported."""
    return get_file_type(filename) is not None


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage."""
    # Remove path components and dangerous characters
    name = os.path.basename(filename)
    return "".join(c for c in name if c.isalnum() or c in ".-_")


def get_storage_path(file_id: str, filename: str) -> str:
    """Get storage path for uploaded file."""
    safe_name = sanitize_filename(filename)
    return f"uploads/{file_id}_{safe_name}"