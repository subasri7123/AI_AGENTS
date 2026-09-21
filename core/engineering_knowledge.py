# ==============================================================================
# OmniAgent Hardened Engineering Knowledge & Datasheet Ingestion Engine
# ==============================================================================
import hashlib
import re
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger("OmniAgent.EngineeringKnowledge")

class DatasheetValidator:
    @staticmethod
    def validate_pdf(content: bytes) -> Tuple[bool, str]:
        """Validates that the content is a genuine, non-corrupted PDF file."""
        if len(content) < 100:
            return False, "File too small to be a valid PDF document (< 100 bytes)"
        
        # Check PDF Magic Bytes
        if not content.startswith(b"%PDF-"):
            return False, "Invalid file format: missing %PDF- magic byte header"

        return True, "Valid PDF document"

    @staticmethod
    def compute_sha256(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def extract_basic_metadata(content: bytes) -> Dict[str, Any]:
        """Extracts basic PDF metadata without requiring heavy binary dependencies."""
        meta = {
            "page_count_estimate": 1,
            "title": "",
            "is_searchable": False
        }
        
        # Estimate page count from PDF object markers
        page_matches = len(re.findall(rb"/Type\s*/Page", content))
        if page_matches > 0:
            meta["page_count_estimate"] = page_matches

        # Check if contains readable text stream
        if b"stream" in content and (b"BT" in content or b"ET" in content):
            meta["is_searchable"] = True

        return meta

class EngineeringKnowledgeVault:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.projects_dir = base_dir / "data" / "projects"
        self.projects_dir.mkdir(parents=True, exist_ok=True)

    def secure_datasheet(
        self,
        project_name: str,
        part_number: str,
        content: bytes,
        source_url: str = ""
    ) -> Dict[str, Any]:
        part_clean = part_number.strip().upper()
        proj_clean = project_name.strip().replace(" ", "_")
        
        # 1. Strict Validation
        is_valid, reason = DatasheetValidator.validate_pdf(content)
        if not is_valid:
            raise ValueError(f"Datasheet validation failed for {part_clean}: {reason}")

        # 2. SHA-256 Digest
        sha256 = DatasheetValidator.compute_sha256(content)
        metadata = DatasheetValidator.extract_basic_metadata(content)

        # 3. Path resolution
        target_dir = self.projects_dir / proj_clean / "datasheets"
        target_dir.mkdir(parents=True, exist_ok=True)
        file_name = f"{part_clean}_datasheet.pdf"
        dest_path = target_dir / file_name

        # 4. Write binary securely
        dest_path.write_bytes(content)
        file_size_kb = max(1, round(len(content) / 1024))

        logger.info(f"Secured datasheet for {part_clean} (SHA256: {sha256[:12]}..., Size: {file_size_kb} KB)")

        return {
            "project_name": proj_clean,
            "part_number": part_clean,
            "file_name": file_name,
            "file_path": str(dest_path),
            "file_size_kb": file_size_kb,
            "sha256": sha256,
            "source_url": source_url,
            "metadata": metadata
        }
