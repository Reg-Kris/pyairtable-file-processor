"""
FastAPI file processing service for Airtable integration.
"""
import logging
import os
from datetime import datetime
from typing import Dict, Any, List
import aiofiles
from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from models import (
    FileRecord, FileType, ProcessingStatus, ProcessingResult, 
    FileData, AirtableRecord
)
from processor import FileProcessor
from utils import get_file_type, is_supported_file, get_storage_path


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="File Processing Service",
    description="Process files for Airtable integration",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize processor
processor = FileProcessor()

# Ensure upload directory exists
os.makedirs("uploads", exist_ok=True)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "File Processing Service", "status": "healthy"}


@app.post("/upload", response_model=Dict[str, str])
async def upload_file(file: UploadFile = File(...)):
    """Upload file for processing."""
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided"
        )

    if not is_supported_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Supported: CSV, PDF, DOCX"
        )

    try:
        # Create file record
        file_type = get_file_type(file.filename)
        record = FileRecord(
            filename=file.filename,
            file_type=file_type,
            content_type=file.content_type or "application/octet-stream",
            size=0  # Will be updated after reading
        )

        # Read and store file
        content = await file.read()
        record.size = len(content)
        
        # Store file on disk
        storage_path = get_storage_path(record.id, record.filename)
        async with aiofiles.open(storage_path, 'wb') as f:
            await f.write(content)

        # Store record
        processor.store_file_record(record)

        logger.info(f"File uploaded: {record.filename} ({record.id})")
        
        return {
            "file_id": record.id,
            "filename": record.filename,
            "status": record.status.value
        }

    except Exception as e:
        logger.error(f"Failed to upload file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}"
        )


@app.post("/process/{file_id}", response_model=ProcessingResult)
async def process_file(file_id: str):
    """Process uploaded file."""
    record = processor.get_file_record(file_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    if record.status == ProcessingStatus.PROCESSING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="File is already being processed"
        )

    try:
        # Read file content
        storage_path = get_storage_path(record.id, record.filename)
        async with aiofiles.open(storage_path, 'rb') as f:
            content = await f.read()

        # Process file
        processed_record = await processor.process_file(file_id, content)
        processed_record.processed_at = datetime.utcnow()

        # Prepare result
        result = ProcessingResult(
            file_id=file_id,
            status=processed_record.status
        )

        if processed_record.status == ProcessingStatus.COMPLETED:
            result.data = processed_record.data
            if processed_record.data:
                result.records_count = processed_record.data.get("count", 0)
        else:
            result.error = processed_record.error_message

        return result

    except Exception as e:
        logger.error(f"Failed to process file {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing failed: {str(e)}"
        )


@app.get("/file/{file_id}", response_model=FileData)
async def get_file_data(file_id: str):
    """Get processed file data in Airtable format."""
    record = processor.get_file_record(file_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    if record.status != ProcessingStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File not processed yet. Status: {record.status.value}"
        )

    # Convert to Airtable format
    airtable_records = processor.convert_to_airtable_format(record)

    return FileData(
        file_id=file_id,
        filename=record.filename,
        file_type=record.file_type,
        records=airtable_records,
        metadata={
            "processed_at": record.processed_at.isoformat() if record.processed_at else None,
            "size": record.size,
            "records_count": len(airtable_records)
        }
    )


@app.get("/status/{file_id}")
async def get_file_status(file_id: str):
    """Get file processing status."""
    record = processor.get_file_record(file_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    return {
        "file_id": file_id,
        "filename": record.filename,
        "status": record.status.value,
        "created_at": record.created_at.isoformat(),
        "processed_at": record.processed_at.isoformat() if record.processed_at else None,
        "error": record.error_message
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)