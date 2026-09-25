import pytest
import os
import json
import tarfile
import hashlib
from pathlib import Path

from scripts.backup_system import run_backup, compute_sha256
from scripts.restore_system import verify_archive, restore_backup

def test_backup_generation_and_manifest(tmp_path):
    """Verifies that backup generation creates a valid tarball and matching manifest."""
    manifest = run_backup(target_dir=tmp_path)

    assert "archive_filename" in manifest
    assert "sha256" in manifest
    assert "created_at_utc" in manifest

    archive_path = tmp_path / manifest["archive_filename"]
    assert archive_path.exists()
    assert archive_path.stat().st_size > 0

    # Verify SHA-256 match
    actual_hash = compute_sha256(archive_path)
    assert actual_hash == manifest["sha256"]

    # Verify tar content has database.sql
    with tarfile.open(archive_path, "r:gz") as tar:
        names = tar.getnames()
        assert "database.sql" in names

def test_backup_verification_and_tamper_detection(tmp_path):
    """Verifies that tampering with the backup archive triggers an integrity failure."""
    manifest = run_backup(target_dir=tmp_path)
    archive_path = tmp_path / manifest["archive_filename"]
    expected_hash = manifest["sha256"]

    # Valid archive check
    assert verify_archive(archive_path, expected_hash) is True

    # Tamper with archive
    with open(archive_path, "ab") as f:
        f.write(b"CORRUPTED_BYTES")

    # Verification must fail
    assert verify_archive(archive_path, expected_hash) is False

def test_restore_verify_only_mode(tmp_path):
    """Tests verify-only mode safely validates archive without modifying production DB."""
    manifest = run_backup(target_dir=tmp_path)
    archive_path = tmp_path / manifest["archive_filename"]

    res = restore_backup(archive_path, verify_only=True)
    assert res["status"] == "verified"
    assert res["archive"] == str(archive_path)
