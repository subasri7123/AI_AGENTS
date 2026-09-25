# ==============================================================================
# Phase 14: Secure File Storage & Access Control Test Suite
# ==============================================================================
import pytest
import hashlib
from fastapi.testclient import TestClient
from core.db.engine import init_pg_tables
from core.storage.file_manager import file_manager
from core.storage.s3_client import s3_client
from api.main import app

client = TestClient(app)

@pytest.mark.asyncio
async def test_file_upload_and_download_integrity():
    """Uploads file, verifies SHA-256 integrity and byte-exact download."""
    await init_pg_tables()

    sample_content = b"OmniAgent Firmware v1.0 Hex Binary: \xaa\xbb\xcc\xdd\x00\x11\x22\x33"
    expected_hash = hashlib.sha256(sample_content).hexdigest()

    rec = await file_manager.upload(
        file_bytes=sample_content,
        filename="firmware_build.bin",
        user_id="engineer_01",
        project_name="Fault_Analyser"
    )

    assert rec["id"] is not None
    assert rec["filename"] == "firmware_build.bin"
    assert rec["file_hash"] == expected_hash
    assert rec["size_bytes"] == len(sample_content)
    assert rec["project_name"] == "Fault_Analyser"

    # Download and verify integrity
    downloaded_bytes, meta = await file_manager.download(rec["id"], user_id="engineer_01")
    assert downloaded_bytes == sample_content
    assert meta["file_hash"] == expected_hash

@pytest.mark.asyncio
async def test_path_traversal_and_malicious_filenames():
    """Verifies that path traversal attacks and null byte injections are blocked."""
    await init_pg_tables()
    payload = b"Malicious payload"

    traversal_filenames = [
        "../../etc/passwd",
        "../../../root/.ssh/id_rsa",
        "/etc/shadow",
        "..\\..\\windows\\system32\\config",
        "legit_name.txt\x00.pdf"
    ]

    for fname in traversal_filenames:
        with pytest.raises(ValueError) as exc:
            await file_manager.upload(payload, filename=fname, user_id="attacker")
        assert "traversal" in str(exc.value).lower() or "invalid filename" in str(exc.value).lower()

@pytest.mark.asyncio
async def test_size_limits_and_empty_files():
    """Rejects empty files and files exceeding size limit."""
    await init_pg_tables()

    # Empty file
    with pytest.raises(ValueError) as exc:
        await file_manager.upload(b"", filename="empty.txt")
    assert "empty" in str(exc.value).lower()

    # Oversized file
    oversized = b"X" * (51 * 1024 * 1024)  # 51MB
    with pytest.raises(ValueError) as exc:
        await file_manager.upload(oversized, filename="huge.bin")
    assert "exceeds maximum allowed size" in str(exc.value).lower()

@pytest.mark.asyncio
async def test_search_and_list_files():
    """Tests filtering by project and text search."""
    await init_pg_tables()

    await file_manager.upload(
        b"Sensor calibration config",
        filename="sensor_calib.json",
        user_id="gowtham",
        project_name="AeroSensor"
    )

    files = await file_manager.list_files(project_name="AeroSensor")
    assert len(files) >= 1
    assert any(f["filename"] == "sensor_calib.json" for f in files)

    search_hits = await file_manager.search(query="sensor_calib", project_name="AeroSensor")
    assert len(search_hits) >= 1
    assert search_hits[0]["filename"] == "sensor_calib.json"

@pytest.mark.asyncio
async def test_deletion_governance_and_hitl_approval():
    """Ensures file deletion requires approval (HITL Level 3) before deleting."""
    await init_pg_tables()

    rec = await file_manager.upload(
        b"Confidential schematic BOM",
        filename="critical_bom.csv",
        user_id="lead_eng",
        project_name="Fault_Analyser"
    )
    file_id = rec["id"]

    # 1. Attempt delete without approval -> blocked & approval request generated
    unapproved_res = await file_manager.delete(file_id=file_id, user_id="lead_eng", approved=False)
    assert unapproved_res["status"] == "approval_required"
    assert "approval_id" in unapproved_res

    # File must still exist
    downloaded, _ = await file_manager.download(file_id)
    assert downloaded == b"Confidential schematic BOM"

    # 2. Delete with approval=True -> permanently deleted
    approved_res = await file_manager.delete(file_id=file_id, user_id="lead_eng", approved=True)
    assert approved_res["status"] == "deleted"

    # File should no longer exist
    with pytest.raises(FileNotFoundError):
        await file_manager.download(file_id)

def test_api_files_endpoints():
    """Tests the FastAPI endpoints for upload, get, download, and delete."""
    # 1. Upload via API
    content = b"PDF schematic preview byte stream"
    response = client.post(
        "/api/files/upload",
        files={"file": ("schematic_rev2.pdf", content, "application/pdf")},
        data={"project_name": "ECU_Gateway", "user_id": "test_dev"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    file_id = data["file"]["id"]
    assert data["file"]["filename"] == "schematic_rev2.pdf"

    # 2. Get Metadata
    get_res = client.get(f"/api/files/{file_id}")
    assert get_res.status_code == 200
    assert get_res.json()["file"]["project_name"] == "ECU_Gateway"

    # 3. Download
    down_res = client.get(f"/api/files/{file_id}/download")
    assert down_res.status_code == 200
    assert down_res.content == content

    # 4. Delete without approval -> approval required
    del_res1 = client.delete(f"/api/files/{file_id}?approved=false")
    assert del_res1.status_code == 200
    assert del_res1.json().get("approval_required") is True

    # 5. Delete with approval -> success
    del_res2 = client.delete(f"/api/files/{file_id}?approved=true")
    assert del_res2.status_code == 200
    assert del_res2.json().get("success") is True

    # 6. Verify 404 after deletion
    get_res_deleted = client.get(f"/api/files/{file_id}")
    assert get_res_deleted.status_code == 404
