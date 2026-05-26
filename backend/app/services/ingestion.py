import io
from pathlib import Path

import pdfplumber
from docx import Document as DocxDocument
from pypdf import PdfReader

from app.errors import AppError, ErrorCode

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        extracted = "\n".join(text_parts)
        if not extracted.strip():
            raise AppError(
                code=ErrorCode.NO_TEXT_LAYER,
                message="This PDF appears to be scanned. Try uploading a text-based PDF or copy-paste the contract text directly.",
            )
        return extracted
    except Exception as e:
        if isinstance(e, AppError):
            raise
        raise AppError(
            code=ErrorCode.FILE_PARSE_FAILED,
            message="Failed to parse the PDF file. The file may be corrupted.",
            details={"error": str(e)},
            status_code=422,
        )


def extract_text_from_pdf_plumber(file_bytes: bytes) -> str:
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            text_parts = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
            extracted = "\n".join(text_parts)
            if not extracted.strip():
                raise AppError(
                    code=ErrorCode.NO_TEXT_LAYER,
                    message="This PDF appears to be scanned. Try uploading a text-based PDF or copy-paste the contract text directly.",
                )
            return extracted
    except Exception as e:
        if isinstance(e, AppError):
            raise
        raise AppError(
            code=ErrorCode.FILE_PARSE_FAILED,
            message="Failed to parse the PDF file. The file may be corrupted.",
            details={"error": str(e)},
            status_code=422,
        )


def extract_text_from_docx(file_bytes: bytes) -> str:
    try:
        doc = DocxDocument(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        extracted = "\n".join(paragraphs)
        if not extracted.strip():
            raise AppError(
                code=ErrorCode.DOCUMENT_TOO_SHORT,
                message="The document appears to be empty.",
                status_code=422,
            )
        return extracted
    except Exception as e:
        if isinstance(e, AppError):
            raise
        raise AppError(
            code=ErrorCode.FILE_PARSE_FAILED,
            message="Failed to parse the DOCX file. The file may be corrupted.",
            details={"error": str(e)},
            status_code=422,
        )


def extract_text_from_txt(file_bytes: bytes) -> str:
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return file_bytes.decode("latin-1")
        except Exception:
            raise AppError(
                code=ErrorCode.FILE_PARSE_FAILED,
                message="Failed to decode the text file. Ensure it is UTF-8 encoded.",
                status_code=422,
            )


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = Path(filename).suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        raise AppError(
            code=ErrorCode.UNSUPPORTED_FILE_TYPE,
            message=f"File type '{ext}' is not supported. Please upload a PDF, DOCX, or TXT file.",
            details={"supported_types": list(SUPPORTED_EXTENSIONS)},
            status_code=415,
        )

    if ext == ".pdf":
        try:
            return extract_text_from_pdf(file_bytes)
        except AppError:
            raise
        except Exception:
            return extract_text_from_pdf_plumber(file_bytes)
    elif ext == ".docx":
        return extract_text_from_docx(file_bytes)
    elif ext == ".txt":
        return extract_text_from_txt(file_bytes)
