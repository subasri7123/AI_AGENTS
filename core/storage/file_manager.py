# ==============================================================================
# OmniAgent Secure File Manager with Access Control & Audit Logging
# ==============================================================================
import os
import re
import uuid
import hashlib
import logging
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy import select, desc, delete as sql_delete
from core.db.engine import AsyncSessionLocal
from core.db.schema import StoredFile
from core.processing.validators import file_validator, ValidationResult
from core.storage.s3_client import s3_client, S3Client
from core.audit import audit_logger, create_approval_request
from core.tools.base import RiskLevel

logger = logging.getLogger("OmniAgent.Storage.FileManager")

class FileManager:
    """
    Secure file storage manager coordinating S3 / local object storage,
    PostgreSQL metadata management, path traversal defense, and HITL governance.
    """

    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

    def __init__(self, client: Optional[S3Client] = None):
        self.storage = client or s3_client

    @classmethod
    def check_path_traversal(cls, filename: str):
        """Strict check rejecting malicious directory traversal patterns."""
        if not filename or "\x00" in filename:
            raise ValueError("Invalid filename: contains null bytes or is empty")
        if ".." in filename or filename.startswith("/") or filename.startswith("\\"):
            raise ValueError(f"Path traversal detected in filename: '{filename}'")

    async def upload(
        self,
        file_bytes: bytes,
        filename: str,
        user_id: str = "user",
        project_name: Optional[str] = None,
        mime_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validates, hashes, uploads, and records metadata for a new file.
        """
        # 1. Path traversal security check
        self.check_path_traversal(filename)
        safe_filename = file_validator.sanitize_filename(filename)

        # 2. Size validation
        size = len(file_bytes)
        if size == 0:
            raise ValueError("File is empty (0 bytes)")
        if size > self.MAX_FILE_SIZE:
            raise ValueError(f"File exceeds maximum allowed size of {self.MAX_FILE_SIZE // (1024*1024)}MB")

        # 3. Extension & MIME detection
        ext = os.path.splitext(safe_filename)[1].lower()
        detected_mime = mime_type
        if not detected_mime:
            mime_map = {
                ".pdf": "application/pdf",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".txt": "text/plain",
                ".md": "text/markdown",
                ".csv": "text/csv",
                ".json": "application/json",
                ".zip": "application/zip",
                ".step": "application/step",
                ".kicad_sch": "text/plain",
                ".kicad_pcb": "text/plain"
            }
            detected_mime = mime_map.get(ext, "application/octet-stream")

        # 4. Hash verification (SHA-256)
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        # 5. Storage key generation
        file_uuid = str(uuid.uuid4())[:8]
        proj_folder = re.sub(r"[^\w\-]", "_", project_name) if project_name else "general"
        user_folder = re.sub(r"[^\w\-]", "_", user_id)
        s3_key = f"{user_folder}/{proj_folder}/{file_uuid}_{safe_filename}"

        # 6. Upload to backend (S3 or local fallback)
        storage_uri = await self.storage.upload(
            key=s3_key,
            data=file_bytes,
            content_type=detected_mime
        )

        # 7. Persist metadata in PostgreSQL
        async with AsyncSessionLocal() as session:
            record = StoredFile(
                filename=safe_filename,
                original_filename=filename,
                mime_type=detected_mime,
                size_bytes=size,
                storage_path=storage_uri,
                s3_key=s3_key,
                project_name=project_name or "",
                file_hash=file_hash,
                user_id=user_id
            )
            session.add(record)
            await session.commit()
            await session.refresh(record)
            file_id = record.id

        # 8. Audit log
        await audit_logger.log(
            action="file.upload",
            user_id=user_id,
            resource_type="file",
            resource_id=str(file_id),
            tool="FileManager",
            result="success",
            risk_level=RiskLevel.LOW_RISK,
            details={"size": size, "hash": file_hash, "project": project_name, "s3_key": s3_key, "filename": safe_filename}
        )

        logger.info(f"File uploaded successfully: ID={file_id}, Name={safe_filename}, Size={size}B")
        return {
            "id": file_id,
            "filename": safe_filename,
            "original_filename": filename,
            "mime_type": detected_mime,
            "size_bytes": size,
            "storage_path": storage_uri,
            "s3_key": s3_key,
            "file_hash": file_hash,
            "project_name": project_name or "",
            "user_id": user_id
        }

    async def download(self, file_id: int, user_id: Optional[str] = None) -> Tuple[bytes, Dict[str, Any]]:
        """
        Fetches file bytes and validates SHA-256 integrity.
        """
        async with AsyncSessionLocal() as session:
            stmt = select(StoredFile).where(StoredFile.id == file_id)
            record = (await session.execute(stmt)).scalar_one_or_none()
            if not record:
                raise FileNotFoundError(f"File ID {file_id} not found")

            # Check authorization if requested
            if user_id and user_id not in ("system", "admin", record.user_id):
                raise PermissionError(f"User '{user_id}' is not authorized to access file {file_id}")

            meta = {
                "id": record.id,
                "filename": record.filename,
                "original_filename": record.original_filename,
                "mime_type": record.mime_type,
                "size_bytes": record.size_bytes,
                "storage_path": record.storage_path,
                "s3_key": record.s3_key,
                "file_hash": record.file_hash,
                "project_name": record.project_name,
                "user_id": record.user_id,
                "created_at": record.created_at
            }

        # Download from storage
        key = record.s3_key or os.path.basename(record.storage_path)
        data = await self.storage.download(key)

        # Integrity verification
        actual_hash = hashlib.sha256(data).hexdigest()
        if actual_hash != record.file_hash:
            raise ValueError(f"Integrity check failed! Expected {record.file_hash}, got {actual_hash}")

        return data, meta

    async def delete(
        self,
        file_id: int,
        user_id: str = "user",
        approved: bool = False
    ) -> Dict[str, Any]:
        """
        Destructive file deletion protected by HITL governance (Level 3).
        """
        async with AsyncSessionLocal() as session:
            stmt = select(StoredFile).where(StoredFile.id == file_id)
            record = (await session.execute(stmt)).scalar_one_or_none()
            if not record:
                raise FileNotFoundError(f"File ID {file_id} not found")

            if not approved:
                # Require human-in-the-loop approval
                appr_id = await create_approval_request(
                    user_id=user_id,
                    action="file.delete",
                    tool="FileManager",
                    risk_level=RiskLevel.DESTRUCTIVE,
                    params={"file_id": file_id, "filename": record.filename, "size": record.size_bytes}
                )
                logger.warning(f"File deletion requires approval. Created approval request {appr_id}")
                return {
                    "status": "approval_required",
                    "approval_id": appr_id,
                    "message": f"Deletion of '{record.filename}' requires human approval (Risk: HIGH)"
                }

            # If approved, perform deletion
            key = record.s3_key or os.path.basename(record.storage_path)
            await self.storage.delete(key)
            await session.execute(sql_delete(StoredFile).where(StoredFile.id == file_id))
            await session.commit()

        # Audit log deletion
        await audit_logger.log(
            action="file.delete",
            user_id=user_id,
            resource_type="file",
            resource_id=str(file_id),
            tool="FileManager",
            result="success",
            risk_level=RiskLevel.DESTRUCTIVE,
            details={"size": record.size_bytes, "hash": record.file_hash, "filename": record.filename}
        )

        logger.info(f"File ID {file_id} ('{record.filename}') permanently deleted by {user_id}")
        return {
            "status": "deleted",
            "file_id": file_id,
            "filename": record.filename
        }

    async def list_files(
        self,
        user_id: Optional[str] = None,
        project_name: Optional[str] = None,
        mime_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """List stored files with optional filters."""
        async with AsyncSessionLocal() as session:
            stmt = select(StoredFile).order_by(desc(StoredFile.id))
            if user_id and user_id not in ("system", "admin"):
                stmt = stmt.where(StoredFile.user_id == user_id)
            if project_name:
                stmt = stmt.where(StoredFile.project_name == project_name)
            if mime_type:
                stmt = stmt.where(StoredFile.mime_type.ilike(f"%{mime_type}%"))

            stmt = stmt.limit(limit)
            records = (await session.execute(stmt)).scalars().all()

            return [
                {
                    "id": r.id,
                    "filename": r.filename,
                    "original_filename": r.original_filename,
                    "mime_type": r.mime_type,
                    "size_bytes": r.size_bytes,
                    "storage_path": r.storage_path,
                    "s3_key": r.s3_key,
                    "project_name": r.project_name,
                    "file_hash": r.file_hash,
                    "user_id": r.user_id,
                    "created_at": r.created_at
                }
                for r in records
            ]

    async def search(
        self,
        query: str,
        user_id: Optional[str] = None,
        project_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search files by filename, original name, or project."""
        clean_q = f"%{query.strip()}%"
        async with AsyncSessionLocal() as session:
            stmt = (
                select(StoredFile)
                .where(
                    (StoredFile.filename.ilike(clean_q)) |
                    (StoredFile.original_filename.ilike(clean_q)) |
                    (StoredFile.project_name.ilike(clean_q))
                )
                .order_by(desc(StoredFile.id))
            )
            if user_id and user_id not in ("system", "admin"):
                stmt = stmt.where(StoredFile.user_id == user_id)
            if project_name:
                stmt = stmt.where(StoredFile.project_name == project_name)

            records = (await session.execute(stmt.limit(50))).scalars().all()
            return [
                {
                    "id": r.id,
                    "filename": r.filename,
                    "original_filename": r.original_filename,
                    "mime_type": r.mime_type,
                    "size_bytes": r.size_bytes,
                    "storage_path": r.storage_path,
                    "project_name": r.project_name,
                    "file_hash": r.file_hash,
                    "user_id": r.user_id,
                    "created_at": r.created_at
                }
                for r in records
            ]

    async def get_metadata(self, file_id: int) -> Optional[Dict[str, Any]]:
        """Fetches metadata for a single file."""
        async with AsyncSessionLocal() as session:
            stmt = select(StoredFile).where(StoredFile.id == file_id)
            r = (await session.execute(stmt)).scalar_one_or_none()
            if not r:
                return None
            return {
                "id": r.id,
                "filename": r.filename,
                "original_filename": r.original_filename,
                "mime_type": r.mime_type,
                "size_bytes": r.size_bytes,
                "storage_path": r.storage_path,
                "s3_key": r.s3_key,
                "project_name": r.project_name,
                "file_hash": r.file_hash,
                "user_id": r.user_id,
                "created_at": r.created_at
            }

file_manager = FileManager()
