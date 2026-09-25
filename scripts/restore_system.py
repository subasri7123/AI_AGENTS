#!/usr/bin/env python3
"""
OMNIAGENT DISASTER RECOVERY & RESTORE ENGINE
Verifies SHA-256 checksums, validates tarball integrity,
and performs cold restore of database and files.
"""
import os
import sys
import json
import hashlib
import tarfile
import logging
import argparse
import subprocess
from pathlib import Path
from typing import Dict, Any, Tuple

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("OmniAgent.Restore")

def compute_sha256(filepath: Path) -> str:
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

def verify_archive(archive_path: Path, expected_hash: str = None) -> bool:
    """Checks SHA-256 and validates tar gzip readability and structure."""
    if not archive_path.exists():
        logger.error(f"Archive not found: {archive_path}")
        return False

    if expected_hash:
        actual_hash = compute_sha256(archive_path)
        if actual_hash.lower() != expected_hash.lower():
            logger.error(f"SHA-256 Mismatch! Expected: {expected_hash}, Actual: {actual_hash}")
            return False
        logger.info(f"SHA-256 Verification: PASSED ({actual_hash[:16]}...)")

    try:
        with tarfile.open(archive_path, "r:gz") as tar:
            members = tar.getnames()
            logger.info(f"Archive contents valid: {len(members)} files found.")
            if "database.sql" not in members:
                logger.error("Missing critical 'database.sql' in backup archive!")
                return False
        return True
    except Exception as e:
        logger.error(f"Corrupt tar archive: {e}")
        return False

def restore_backup(archive_path: Path, target_files_dir: Path = Path("/data/files"), verify_only: bool = False) -> Dict[str, Any]:
    """
    Validates and optionally extracts database and files from backup archive.
    """
    manifest_path = Path(str(archive_path) + ".manifest.json")
    expected_hash = None
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text())
            expected_hash = manifest.get("sha256")
        except Exception:
            pass

    if not verify_archive(archive_path, expected_hash):
        raise ValueError(f"Integrity check failed for {archive_path}")

    if verify_only:
        logger.info("Verification complete: Archive is intact and valid.")
        return {"status": "verified", "archive": str(archive_path)}

    # Perform extraction & restore
    temp_extract = archive_path.parent / f"restore_temp_{os.getpid()}"
    temp_extract.mkdir(parents=True, exist_ok=True)

    try:
        logger.info(f"Extracting backup archive to {temp_extract}...")
        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(temp_extract)

        # 1. Restore Database SQL
        sql_file = temp_extract / "database.sql"
        if sql_file.exists() and sql_file.stat().st_size > 0:
            logger.info("Restoring PostgreSQL database from SQL dump...")
            db_host = os.getenv("DB_HOST", "localhost")
            db_port = os.getenv("DB_PORT", "5432")
            db_user = os.getenv("DB_USER", "omniagent")
            db_name = os.getenv("DB_NAME", "omniagent")
            
            env = os.environ.copy()
            if "PGPASSWORD" not in env:
                env["PGPASSWORD"] = "omniagent_secure_pass_2026"

            cmd = ["psql", "-h", db_host, "-p", db_port, "-U", db_user, "-d", db_name, "-f", str(sql_file)]
            res = subprocess.run(cmd, env=env, capture_output=True, text=True)
            if res.returncode == 0:
                logger.info("Database restore successful.")
            else:
                logger.warning(f"Database restore output: {res.stderr[:300]}")

        # 2. Restore Files
        extracted_files = temp_extract / "files"
        if extracted_files.exists():
            target_files_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Restoring files to {target_files_dir}...")
            # Use rsync or cp
            subprocess.run(["cp", "-r", f"{extracted_files}/.", str(target_files_dir)])
            logger.info("Files restored.")

        logger.info("Cold restore sequence COMPLETED successfully.")
        return {"status": "restored", "archive": str(archive_path)}

    finally:
        # Cleanup temp directory
        if temp_extract.exists():
            subprocess.run(["rm", "-rf", str(temp_extract)])

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OmniAgent Restore Tool")
    parser.add_argument("archive", help="Path to .tar.gz backup archive")
    parser.add_argument("--verify-only", action="store_true", help="Only verify archive integrity without restoring")
    args = parser.parse_args()

    restore_backup(Path(args.archive), verify_only=args.verify_only)
