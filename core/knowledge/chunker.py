# ==============================================================================
# OmniAgent Knowledge Document Chunker
# ==============================================================================
import re
from typing import List, Dict, Any

class DocumentChunker:
    """Splits structured and unstructured text into overlapping chunks for embedding."""

    def __init__(self, chunk_size: int = 600, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_text(
        self, 
        text: str, 
        page_number: int = 1, 
        section: str = ""
    ) -> List[Dict[str, Any]]:
        """Splits single-page or section text into overlapping chunks."""
        if not text or not text.strip():
            return []

        clean_text = re.sub(r"\s+", " ", text).strip()
        if len(clean_text) <= self.chunk_size:
            return [{
                "content": clean_text,
                "page_number": page_number,
                "section": section,
                "start_char": 0,
                "end_char": len(clean_text)
            }]

        chunks = []
        start = 0
        text_len = len(clean_text)

        while start < text_len:
            end = min(start + self.chunk_size, text_len)
            
            # If not at the end of the text, try to find a natural boundary (period, newline, or space)
            if end < text_len:
                boundary = clean_text.rfind(". ", start, end)
                if boundary != -1 and boundary > start + (self.chunk_size // 2):
                    end = boundary + 1  # include the period
                else:
                    space = clean_text.rfind(" ", start, end)
                    if space != -1 and space > start + (self.chunk_size // 2):
                        end = space

            chunk_content = clean_text[start:end].strip()
            if chunk_content:
                chunks.append({
                    "content": chunk_content,
                    "page_number": page_number,
                    "section": section,
                    "start_char": start,
                    "end_char": end
                })

            if end >= text_len:
                break

            start = max(end - self.overlap, start + 1)

        return chunks

    def chunk_document_pages(
        self, 
        pages: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Takes extracted pages [{"page_number": 1, "text": "...", "section": "..."}] and generates indexed chunks."""
        all_chunks = []
        chunk_idx = 0
        for page in pages:
            page_num = page.get("page_number", 1)
            section = page.get("section", "")
            raw_text = page.get("text", "")
            
            page_chunks = self.chunk_text(raw_text, page_number=page_num, section=section)
            for c in page_chunks:
                c["chunk_index"] = chunk_idx
                chunk_idx += 1
                all_chunks.append(c)

        return all_chunks

document_chunker = DocumentChunker()
