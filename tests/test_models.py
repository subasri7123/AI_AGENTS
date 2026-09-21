import pytest
from core.models import (
    ProjectModel, DatasheetModel, TaskModel,
    FinanceModel, JobModel, ApprovalModel, MemoryModel
)

def test_project_model():
    p = ProjectModel(name="Fault_Analyser", mcu_chip="ESP32")
    assert p.id is not None
    assert p.name == "Fault_Analyser"
    assert p.mcu_chip == "ESP32"

def test_datasheet_model():
    ds = DatasheetModel(
        part_number="INA219",
        file_name="INA219_datasheet.pdf",
        file_path="data/projects/Fault_Analyser/datasheets/INA219_datasheet.pdf",
        sha256="abc12345"
    )
    assert ds.part_number == "INA219"
    assert ds.sha256 == "abc12345"

def test_job_and_approval_model():
    job = JobModel(job_type="datasheet_download", payload={"part": "ESP32"})
    assert job.status == "queued"
    assert job.retry_count == 0

    appr = ApprovalModel(
        job_id=job.id,
        tool_name="delete_project",
        risk_level=3,
        description="Delete Fault_Analyser"
    )
    assert appr.risk_level == 3
    assert appr.status == "pending"
