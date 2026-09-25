# ==============================================================================
# Phase 13: End-to-End Datasheet Automation Tests
# ==============================================================================
import os
import pytest
import tempfile
import fitz

from core.tools.datasheet_tools import (
    SearchDatasheetTool, SearchDatasheetInput,
    FetchDatasheetTool, FetchDatasheetInput,
    DeliverDatasheetTool, DeliverDatasheetInput
)
from core.tools.registry import tool_registry
from core.tools.base import RiskLevel
from core.database import DB
from core.db.engine import init_pg_tables

@pytest.mark.asyncio
async def test_search_datasheet_tool():
    tool = SearchDatasheetTool()
    assert tool.risk_level == RiskLevel.READ_ONLY

    # 1. Search known manufacturer part
    res = await tool.execute(SearchDatasheetInput(component="ESP32-S3"))
    assert res["status"] == "success"
    assert len(res["results"]) > 0
    top = res["results"][0]
    assert "ESP32" in top["component"]
    assert "Espressif" in top["manufacturer"]

    # 2. Search sensor
    s_res = await tool.execute(SearchDatasheetInput(component="IIS3DWB"))
    assert s_res["status"] == "success"
    assert any("STMicroelectronics" in r.get("manufacturer", "") for r in s_res["results"])

@pytest.mark.asyncio
async def test_deliver_datasheet_tool():
    await init_pg_tables()
    tool = DeliverDatasheetTool()
    assert tool.risk_level == RiskLevel.LOW_RISK

    # 1. Non-existent component
    fail_res = await tool.execute(DeliverDatasheetInput(component="NON_EXISTENT_CHIP_9999"))
    assert fail_res["delivered"] is False
    assert "not found" in fail_res["error"]

    # 2. Existing cached datasheet
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name
    doc = fitz.open()
    p = doc.new_page()
    p.insert_text((50, 50), "TEST_CHIP_888 Datasheet Content")
    doc.save(pdf_path)
    doc.close()

    try:
        DB.add_datasheet(
            project_name="Fault_Analyser",
            part_number="TEST_CHIP_888",
            description="Test Sensor Datasheet",
            file_name=os.path.basename(pdf_path),
            file_path=pdf_path,
            file_size_kb=10
        )

        ok_res = await tool.execute(DeliverDatasheetInput(component="TEST_CHIP_888"))
        assert ok_res["delivered"] is True
        assert ok_res["file_path"] == pdf_path
    finally:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)

def test_registry_datasheet_tools_registered():
    tools = {t.name: t for t in tool_registry.list_tools()}
    assert "search_datasheet" in tools
    assert "fetch_datasheet" in tools
    assert "deliver_datasheet" in tools

    assert tools["search_datasheet"].risk_level == RiskLevel.READ_ONLY
    assert tools["fetch_datasheet"].risk_level == RiskLevel.EXTERNAL
    assert tools["deliver_datasheet"].risk_level == RiskLevel.LOW_RISK
