import os
import asyncio
import logging
from pathlib import Path
from typing import Optional
from config import settings

logger = logging.getLogger("OmniAgent.Storage.S3")

class S3Client:
    def __init__(
        self,
        bucket: Optional[str] = None,
        region: Optional[str] = None,
        local_dir: Optional[str] = None
    ):
        self.bucket = bucket or settings.S3_BUCKET
        self.region = region or settings.S3_REGION or "us-east-1"
        
        default_local = Path("/data/files") if os.path.exists("/data") else Path("data/storage")
        self.local_dir = Path(local_dir or os.getenv("STORAGE_LOCAL_DIR", str(default_local)))
        self.local_dir.mkdir(parents=True, exist_ok=True)

        self.aws_access_key_id = settings.AWS_ACCESS_KEY_ID
        self.aws_secret_access_key = getattr(settings, 'AWS_SECRET_ACCESS_KEY', '')
        self.bucket_name = self.bucket

        self._s3 = None
        self._init_client()

    def is_configured(self) -> bool:
        return bool(
            self.aws_access_key_id and 
            self.aws_secret_access_key and 
            self.bucket_name
        )

    def _init_client(self):
        if self.is_configured():
            try:
                import boto3
                self._s3 = boto3.client(
                    "s3",
                    region_name=self.region,
                    aws_access_key_id=self.aws_access_key_id,
                    aws_secret_access_key=self.aws_secret_access_key
                )
                logger.info(f"Initialized AWS S3 Client for bucket: {self.bucket_name} ({self.region})")
            except Exception as e:
                # Do NOT fall back to local storage when S3 is configured but fails
                raise RuntimeError(f"S3 init failed: {e}. Check AWS credentials and bucket configuration.")
        else:
            logger.info(f"S3 not fully configured. Using local storage fallback at {self.local_dir}")
            self._s3 = None

    def is_s3_enabled(self) -> bool:
        return self.is_configured()

    async def upload_file(self, key: str, data: bytes) -> dict:
        if not self.is_configured():
            return {"success": False, "error": "S3 not configured", "status": "not_configured"}
        try:
            def _s3_upload():
                self._s3.put_object(
                    Bucket=self.bucket_name,
                    Key=key,
                    Body=data,
                    ContentType="application/octet-stream"
                )
            await asyncio.to_thread(_s3_upload)
            return {"success": True, "s3_key": key, "bucket": self.bucket_name}
        except Exception as e:
            raise RuntimeError(f"S3 upload failed: {e}. Check AWS credentials and bucket configuration.")

    async def upload(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        key = key.lstrip("/").replace("\\", "/")

        if self.is_configured():
            try:
                def _s3_upload():
                    self._s3.put_object(
                        Bucket=self.bucket_name,
                        Key=key,
                        Body=data,
                        ContentType=content_type
                    )
                await asyncio.to_thread(_s3_upload)
                storage_uri = f"s3://{self.bucket_name}/{key}"
                logger.info(f"Uploaded {len(data)} bytes to {storage_uri}")
                return storage_uri
            except Exception as e:
                raise RuntimeError(f"S3 upload failed: {e}. Check AWS credentials and bucket configuration.")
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
        key = key.lstrip("/").replace("\\", "/")
        if self.is_configured():
            try:
                def _s3_download():
                    resp = self._s3.get_object(Bucket=self.bucket_name, Key=key)
                    return resp["Body"].read()
                return await asyncio.to_thread(_s3_download)
            except Exception as e:
                raise RuntimeError(f"S3 download failed: {e}. Check AWS credentials and bucket configuration.")
        else:
            local_path = self.local_dir / key
            if not local_path.exists():
                raise FileNotFoundError(f"File key '{key}' not found in storage at {local_path}")
            def _local_read():
                with open(local_path, "rb") as f:
                    return f.read()
            return await asyncio.to_thread(_local_read)

    async def delete(self, key: str) -> bool:
        key = key.lstrip("/").replace("\\", "/")
        if self.is_configured():
            try:
                def _s3_delete():
                    self._s3.delete_object(Bucket=self.bucket_name, Key=key)
                await asyncio.to_thread(_s3_delete)
                return True
            except Exception as e:
                raise RuntimeError(f"S3 delete failed: {e}. Check AWS credentials and bucket configuration.")
        else:
            local_path = self.local_dir / key
            if local_path.exists():
                def _local_del():
                    os.remove(local_path)
                await asyncio.to_thread(_local_del)
                return True
            return False

    async def generate_presigned_url(self, key: str, expires: int = 3600) -> str:
        key = key.lstrip("/").replace("\\", "/")
        if self.is_configured():
            try:
                def _presign():
                    return self._s3.generate_presigned_url(
                        "get_object",
                        Params={"Bucket": self.bucket_name, "Key": key},
                        ExpiresIn=expires
                    )
                return await asyncio.to_thread(_presign)
            except Exception as e:
                raise RuntimeError(f"S3 presigned URL failed: {e}.")
        else:
            return f"/api/files/download_by_key?key={key}"

    async def exists(self, key: str) -> bool:
        key = key.lstrip("/").replace("\\", "/")
        if self.is_configured():
            try:
                def _head():
                    self._s3.head_object(Bucket=self.bucket_name, Key=key)
                await asyncio.to_thread(_head)
                return True
            except Exception:
                return False
        else:
            local_path = self.local_dir / key
            return local_path.exists()

s3_client = S3Client()
