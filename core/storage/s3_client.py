# ==============================================================================
# OmniAgent S3 & Local Storage Client
# ==============================================================================
import os
import asyncio
import logging
from pathlib import Path
from typing import Optional
from config import settings

logger = logging.getLogger("OmniAgent.Storage.S3")

class S3Client:
    """
    S3-compatible object storage client with automatic local filesystem fallback.
    Uses AWS S3 / MinIO when configured; otherwise falls back to /data/files.
    """

    def __init__(
        self,
        bucket: Optional[str] = None,
        region: Optional[str] = None,
        local_dir: Optional[str] = None
    ):
        self.bucket = bucket or settings.S3_BUCKET
        self.region = region or settings.S3_REGION or "us-east-1"
        
        # Local storage fallback directory
        default_local = Path("/data/files") if os.path.exists("/data") else Path("data/storage")
        self.local_dir = Path(local_dir or os.getenv("STORAGE_LOCAL_DIR", str(default_local)))
        self.local_dir.mkdir(parents=True, exist_ok=True)

        self._s3 = None
        self._init_client()

    def _init_client(self):
        """Initializes boto3 client if credentials and bucket are present."""
        if self.bucket and settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            try:
                import boto3
                self._s3 = boto3.client(
                    "s3",
                    region_name=self.region,
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
                )
                logger.info(f"Initialized AWS S3 Client for bucket: {self.bucket} ({self.region})")
            except Exception as e:
                logger.warning(f"Failed to initialize S3 client: {e}. Falling back to local storage.")
                self._s3 = None
        else:
            logger.info(f"S3 not fully configured. Using local storage fallback at {self.local_dir}")
            self._s3 = None

    def is_s3_enabled(self) -> bool:
        return self._s3 is not None and bool(self.bucket)

    async def upload(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Uploads data to S3 or local storage, returning the storage path."""
        # Sanitize relative key
        key = key.lstrip("/").replace("\\", "/")

        if self.is_s3_enabled():
            def _s3_upload():
                self._s3.put_object(
                    Bucket=self.bucket,
                    Key=key,
                    Body=data,
                    ContentType=content_type
                )
            await asyncio.to_thread(_s3_upload)
            storage_uri = f"s3://{self.bucket}/{key}"
            logger.info(f"Uploaded {len(data)} bytes to {storage_uri}")
            return storage_uri
        else:
            local_path = self.local_dir / key
            local_path.parent.mkdir(parents=True, exist_ok=True)
            
            def _local_write():
                with open(local_path, "wb") as f:
                    f.write(data)
            await asyncio.to_thread(_local_write)
            logger.info(f"Saved {len(data)} bytes to local storage: {local_path}")
            return str(local_path)

    async def download(self, key: str) -> bytes:
        """Downloads data by key from S3 or local storage."""
        key = key.lstrip("/").replace("\\", "/")

        if self.is_s3_enabled():
            def _s3_download():
                resp = self._s3.get_object(Bucket=self.bucket, Key=key)
                return resp["Body"].read()
            return await asyncio.to_thread(_s3_download)
        else:
            local_path = self.local_dir / key
            if not local_path.exists():
                raise FileNotFoundError(f"File key '{key}' not found in storage at {local_path}")
            
            def _local_read():
                with open(local_path, "rb") as f:
                    return f.read()
            return await asyncio.to_thread(_local_read)

    async def delete(self, key: str) -> bool:
        """Deletes object by key from S3 or local storage."""
        key = key.lstrip("/").replace("\\", "/")

        if self.is_s3_enabled():
            def _s3_delete():
                self._s3.delete_object(Bucket=self.bucket, Key=key)
            await asyncio.to_thread(_s3_delete)
            return True
        else:
            local_path = self.local_dir / key
            if local_path.exists():
                def _local_del():
                    os.remove(local_path)
                await asyncio.to_thread(_local_del)
                return True
            return False

    async def generate_presigned_url(self, key: str, expires: int = 3600) -> str:
        """Generates a presigned URL or direct link for downloading."""
        key = key.lstrip("/").replace("\\", "/")

        if self.is_s3_enabled():
            def _presign():
                return self._s3.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self.bucket, "Key": key},
                    ExpiresIn=expires
                )
            return await asyncio.to_thread(_presign)
        else:
            return f"/api/files/download_by_key?key={key}"

    async def exists(self, key: str) -> bool:
        """Checks if a key exists in storage."""
        key = key.lstrip("/").replace("\\", "/")

        if self.is_s3_enabled():
            try:
                def _head():
                    self._s3.head_object(Bucket=self.bucket, Key=key)
                await asyncio.to_thread(_head)
                return True
            except Exception:
                return False
        else:
            local_path = self.local_dir / key
            return local_path.exists()

s3_client = S3Client()
