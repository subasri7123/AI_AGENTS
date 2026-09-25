# ==============================================================================
# OmniAgent Document Extractor (PyMuPDF / PyPDF / Text)
# ==============================================================================
import os
import hashlib
import logging
from typing import Dict, Any, List

logger = logging.getLogger("OmniAgent.Knowledge.Extractor")

class DocumentExtractor:
    """Multi-format document text and structure extraction engine."""

    def extract(self, file_path: str) -> Dict[str, Any]:
        """Extract pages and metadata from a file."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        file_hash = self.compute_file_hash(file_path)
        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()

        if ext == ".pdf":
            return self._extract_pdf(file_path, filename, file_hash)
        else:
            return self._extract_text(file_path, filename, file_hash)

    def compute_file_hash(self, file_path: str) -> str:
        """Calculates SHA-256 fingerprint for document deduplication."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    def _extract_pdf(self, file_path: str, filename: str, file_hash: str) -> Dict[str, Any]:
        pages = []
        page_count = 0

        # Strategy 1: PyMuPDF (fitz)
        try:
            import fitz
            doc = fitz.open(file_path)
            page_count = len(doc)
            for idx in range(page_count):
                page = doc[idx]
                text = page.get_text("text").strip()
                # Simple section header detector from first non-empty line
                first_line = text.split("\n")[0][:100] if text else ""
                pages.append({
                    "page_number": idx + 1,
                    "text": text,
                    "section": first_line
                })
            doc.close()
            logger.info(f"Extracted {page_count} pages from {filename} using PyMuPDF")
            return {
                "filename": filename,
                "file_hash": file_hash,
                "page_count": page_count,
                "pages": pages
            }
        except Exception as e:
            logger.warning(f"PyMuPDF extraction failed for {filename}: {e}. Trying PyPDF fallback...")

        # Strategy 2: pypdf fallback
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            page_count = len(reader.pages)
            for idx in range(page_count):
                page = reader.pages[idx]
                text = (page.extract_text() or "").strip()
                first_line = text.split("\n")[0][:100] if text else ""
                pages.append({
                    "page_number": idx + 1,
                    "text": text,
                    "section": first_line
                })
            logger.info(f"Extracted {page_count} pages from {filename} using PyPDF")
            return {
                "filename": filename,
                "file_hash": file_hash,
                "page_count": page_count,
                "pages": pages
            }
        except Exception as e:
            logger.error(f"PyPDF extraction failed for {filename}: {e}")

        # Strategy 3: Empty fallback
        return {
            "filename": filename,
            "file_hash": file_hash,
            "page_count": 0,
            "pages": []
        }

    def _extract_text(self, file_path: str, filename: str, file_hash: str) -> Dict[str, Any]:
        """Handles Markdown, plain text, headers, and code docs."""
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        # Split markdown or headers into pseudo-pages
        sections = content.split("\n# ")
        pages = []
        if len(sections) > 1:
            for idx, sec in enumerate(sections):
                header = sec.split("\n")[0].strip("# ") if idx > 0 else "Introduction"
                full_text = f"# {sec}" if idx > 0 else sec
                pages.append({
                    "page_number": idx + 1,
                    "text": full_text.strip(),
                    "section": header[:100]
                })
        else:
            pages.append({
                "page_number": 1,
                "text": content.strip(),
                "section": "Main"
            })

        return {
            "filename": filename,
            "file_hash": file_hash,
            "page_count": len(pages),
            "pages": pages
        }

document_extractor = DocumentExtractor()
