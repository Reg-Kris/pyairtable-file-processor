"""
File processing service for extracting data from various file formats.
"""
import csv
import io
import logging
from typing import Dict, Any, List, Optional
import pandas as pd
import PyPDF2
from docx import Document
from models import FileType, FileRecord, ProcessingStatus, AirtableRecord


logger = logging.getLogger(__name__)


class FileProcessor:
    """File processing service."""

    def __init__(self):
        self.file_store: Dict[str, FileRecord] = {}

    async def process_file(self, file_id: str, file_content: bytes) -> FileRecord:
        """Process uploaded file and extract data."""
        if file_id not in self.file_store:
            raise ValueError(f"File {file_id} not found")

        record = self.file_store[file_id]
        record.status = ProcessingStatus.PROCESSING

        try:
            if record.file_type == FileType.CSV:
                data = await self._process_csv(file_content)
            elif record.file_type == FileType.PDF:
                data = await self._process_pdf(file_content)
            elif record.file_type == FileType.DOCX:
                data = await self._process_docx(file_content)
            else:
                raise ValueError(f"Unsupported file type: {record.file_type}")

            record.data = data
            record.status = ProcessingStatus.COMPLETED
            logger.info(f"Successfully processed file {file_id}")

        except Exception as e:
            record.status = ProcessingStatus.FAILED
            record.error_message = str(e)
            logger.error(f"Failed to process file {file_id}: {e}")

        return record

    async def _process_csv(self, content: bytes) -> Dict[str, Any]:
        """Process CSV file."""
        text_content = content.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(text_content))
        
        records = []
        for row in csv_reader:
            # Clean empty values
            cleaned_row = {k: v for k, v in row.items() if v is not None}
            records.append(cleaned_row)

        return {
            "records": records,
            "count": len(records),
            "columns": list(records[0].keys()) if records else []
        }

    async def _process_pdf(self, content: bytes) -> Dict[str, Any]:
        """Process PDF file and extract text."""
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
        
        text_content = ""
        for page in pdf_reader.pages:
            text_content += page.extract_text() + "\n"

        # Split into paragraphs for better structure
        paragraphs = [p.strip() for p in text_content.split('\n\n') if p.strip()]

        return {
            "text": text_content.strip(),
            "paragraphs": paragraphs,
            "page_count": len(pdf_reader.pages),
            "word_count": len(text_content.split())
        }

    async def _process_docx(self, content: bytes) -> Dict[str, Any]:
        """Process DOCX file and extract text and tables."""
        doc = Document(io.BytesIO(content))
        
        # Extract paragraphs
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        
        # Extract tables
        tables = []
        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                table_data.append(row_data)
            if table_data:
                tables.append(table_data)

        full_text = "\n".join(paragraphs)

        return {
            "text": full_text,
            "paragraphs": paragraphs,
            "tables": tables,
            "table_count": len(tables),
            "word_count": len(full_text.split())
        }

    def store_file_record(self, record: FileRecord) -> None:
        """Store file record."""
        self.file_store[record.id] = record

    def get_file_record(self, file_id: str) -> Optional[FileRecord]:
        """Get file record by ID."""
        return self.file_store.get(file_id)

    def convert_to_airtable_format(self, record: FileRecord) -> List[AirtableRecord]:
        """Convert processed data to Airtable-compatible format."""
        if not record.data or record.status != ProcessingStatus.COMPLETED:
            return []

        airtable_records = []

        if record.file_type == FileType.CSV:
            # Convert CSV records to Airtable format
            for row in record.data.get("records", []):
                airtable_records.append(AirtableRecord(fields=row))

        elif record.file_type in [FileType.PDF, FileType.DOCX]:
            # Create single record with extracted content
            fields = {
                "filename": record.filename,
                "file_type": record.file_type.value,
                "content": record.data.get("text", ""),
                "word_count": record.data.get("word_count", 0)
            }
            
            if record.file_type == FileType.PDF:
                fields["page_count"] = record.data.get("page_count", 0)
            elif record.file_type == FileType.DOCX:
                fields["table_count"] = record.data.get("table_count", 0)

            airtable_records.append(AirtableRecord(fields=fields))

        return airtable_records