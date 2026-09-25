# ==============================================================================
# OmniAgent File Security & Validation Pipeline
# ==============================================================================
import os
import re
from typing import Dict, Any, Optional

MAGIC_BYTES = {
    "pdf": b"%PDF-",
    "png": b"\x89PNG\r\n\x1a\n",
    "jpg": b"\xff\xd8\xff",
    "jpeg": b"\xff\xd8\xff",
    "zip": b"PK\x03\x04"
}

class ValidationResult:
    def __init__(self, valid: bool, error: Optional[str] = None, mime_type: str = "", size_bytes: int = 0):
        self.valid = valid
        self.error = error
        self.mime_type = mime_type
        self.size_bytes = size_bytes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "valid": self.valid,
            "error": self.error,
            "mime_type": self.mime_type,
            "size_bytes": self.size_bytes
        }

class FileValidator:
    """Rigorous security-first file validation preventing path traversals and malicious uploads."""

    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB limit

    ALLOWED_EXTENSIONS = {
        ".pdf", ".png", ".jpg", ".jpeg", ".txt", ".md", ".csv", ".json", ".zip"
    }

    @classmethod
    def sanitize_filename(cls, filename: str) -> str:
        """Strips path traversals and invalid characters."""
        clean = os.path.basename(filename)
        clean = re.sub(r"[^\w\.\-_]", "_", clean)
        return clean or "unnamed_file"

    @classmethod
    def validate(cls, file_path: str) -> ValidationResult:
        """Validates file existence, size, extension, and magic header bytes."""
        if not os.path.exists(file_path):
            return ValidationResult(valid=False, error="File does not exist on disk")

        size = os.path.getsize(file_path)
        if size == 0:
            return ValidationResult(valid=False, error="File is empty (0 bytes)")

        if size > cls.MAX_FILE_SIZE:
            return ValidationResult(
                valid=False, 
                error=f"File exceeds maximum allowed size of {cls.MAX_FILE_SIZE // (1024*1024)}MB",
                size_bytes=size
            )

        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()
        if ext not in cls.ALLOWED_EXTENSIONS:
            return ValidationResult(valid=False, error=f"File extension '{ext}' is not permitted", size_bytes=size)

        # Magic byte check for binary formats
        clean_ext = ext.lstrip(".")
        expected_magic = MAGIC_BYTES.get(clean_ext)
        if expected_magic:
            with open(file_path, "rb") as f:
                header = f.read(len(expected_magic))
                if header != expected_magic:
                    return ValidationResult(
                        valid=False, 
                        error=f"File header mismatch: file does not match true '{clean_ext}' binary signature",
                        size_bytes=size
                    )

        # Detect MIME
        mime_map = {
            ".pdf": "application/pdf",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".txt": "text/plain",
            ".md": "text/markdown",
            ".csv": "text/csv",
            ".json": "application/json",
            ".zip": "application/zip"
        }
        return ValidationResult(valid=True, mime_type=mime_map.get(ext, "application/octet-stream"), size_bytes=size)

file_validator = FileValidator()
