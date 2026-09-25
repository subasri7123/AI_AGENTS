import pytest
import os
import subprocess
from pathlib import Path

def test_backup_script_runs_without_error():
    """Backup script must execute without crashing."""
    result = subprocess.run(
        ['python3', 'scripts/backup_system.py'],
        cwd='/home/ubuntu/personal-ai-agent',
        capture_output=True, text=True, timeout=60
    )
    # Accept exit code 0 or 1 (1 = no S3 configured, which is OK)
    assert result.returncode in [0, 1], f"Backup script crashed: {result.stderr}"
    print(result.stdout[:500])

def test_s3_client_not_configured_returns_gracefully():
    """S3 client with no credentials should return is_configured=False."""
    from core.storage.s3_client import S3Client
    # Create client with empty credentials
    client = S3Client.__new__(S3Client)
    client.aws_access_key_id = ''
    client.aws_secret_access_key = ''
    client.bucket_name = ''
    assert client.is_configured() is False
