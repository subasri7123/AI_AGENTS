import pytest
from core.approvals import approval_manager
from core.tools.engineering_tools import CreateProjectTool, DeleteProjectTool
from core.database import DB

@pytest.mark.asyncio
async def test_hitl_approval_lifecycle():
    # 1. Create a project to test deletion
    proj = DB.add_work_project(name="Project_To_Delete", mcu_chip="STM32")
    
    del_tool = DeleteProjectTool()
    assert approval_manager.needs_approval(del_tool.risk_level) is True
    
    # 2. Register approval request
    req = approval_manager.create_request(
        tool=del_tool,
        params={"project_id": proj["id"]},
        reason="Testing human in the loop deletion flow"
    )
    assert req.status == "pending"
    assert len(approval_manager.list_pending()) >= 1
    
    # 3. Approve and execute
    res = await approval_manager.approve(req.id)
    assert res["success"] is True
    assert res["tool_result"]["success"] is True
    assert len(approval_manager.list_pending()) == 0
