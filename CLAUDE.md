# File Processing Service

A simple FastAPI service for processing files (CSV, PDF, DOCX) and converting them to Airtable-compatible format.

## Features

- **File Upload**: Support for CSV, PDF, and DOCX files
- **Async Processing**: Non-blocking file processing
- **Data Extraction**: 
  - CSV: Parse to structured records
  - PDF: Extract text content
  - DOCX: Extract text and table data
- **Airtable Format**: Convert extracted data to Airtable-compatible records
- **Status Tracking**: Monitor processing status

## API Endpoints

### POST /upload
Upload a file for processing.
- **Input**: Multipart form with file
- **Output**: `{"file_id": "uuid", "filename": "name", "status": "pending"}`

### POST /process/{file_id}
Process an uploaded file.
- **Output**: Processing result with extracted data

### GET /file/{file_id}
Get processed file data in Airtable format.
- **Output**: FileData with Airtable records

### GET /status/{file_id}
Check file processing status.
- **Output**: Current status and metadata

## File Support

- **CSV**: Parsed into structured records with column mapping
- **PDF**: Text extraction with paragraph segmentation
- **DOCX**: Text and table extraction

## Usage Example

```python
import requests
import json

# Upload file
with open('data.csv', 'rb') as f:
    response = requests.post('http://localhost:8000/upload', 
                           files={'file': f})
    file_id = response.json()['file_id']

# Process file
response = requests.post(f'http://localhost:8000/process/{file_id}')
print(response.json())

# Get Airtable-formatted data
response = requests.get(f'http://localhost:8000/file/{file_id}')
airtable_data = response.json()
```

## Running the Service

```bash
pip install -r requirements.txt
python main.py
```

The service runs on `http://localhost:8000` with automatic API documentation at `/docs`.

## Architecture

- **models.py**: Pydantic models for data validation
- **processor.py**: Core file processing logic
- **utils.py**: File handling utilities
- **main.py**: FastAPI application and endpoints

Total lines: ~300 (within limit)
- main.py: 130 lines
- processor.py: 90 lines  
- models.py: 50 lines
- utils.py: 30 lines