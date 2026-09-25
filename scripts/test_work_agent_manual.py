import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.database import init_db, DB
from core.registry import registry
from agents.personal_agent import PersonalAgent
from agents.work_agent import WorkAgent

async def run_work_tests():
    print("=== Testing Work, PCB & Firmware Agent ===")
    init_db()
    
    # 1. Register agents
    personal_agent = PersonalAgent()
    work_agent = WorkAgent()
    registry.register(personal_agent)
    registry.register(work_agent)
    
    agents = registry.list_agents()
    print(f"Registered agents: {[a['name'] for a in agents]}")
    assert len(agents) == 2, "Failed: Not both agents registered"

    # 2. Test Project Creation
    print("\n--- Testing Project Creation ---")
    res_proj = await registry.dispatch("Create project Fault_Analyser with MCU ESP32 PCB rev 4.0")
    print(f"Agent response:\n{res_proj['response']}")
    projs = DB.get_work_projects()
    print(f"Projects in DB: {len(projs)} (Latest: '{projs[0]['name']}')")
    assert len(projs) >= 1, "Project creation failed"

    # 3. Test Datasheet Fetching & Storage
    print("\n--- Testing Datasheet Collection & Storage ---")
    res_ds = await registry.dispatch("Fetch datasheet for INA219 for project Fault_Analyser")
    print(f"Agent response:\n{res_ds['response']}")
    assert len(res_ds['actions_taken']) > 0, "Datasheet action not taken"
    
    datasheets = DB.get_datasheets(project_name="Fault_Analyser")
    print(f"Datasheets in DB: {len(datasheets)} (Latest: '{datasheets[0]['part_number']}', File: '{datasheets[0]['file_name']}')")
    assert len(datasheets) >= 1, "Datasheet was not saved to DB"
    
    # Verify physical file existence in project folder
    file_path = Path(datasheets[0]['file_path'])
    print(f"Checking physical file: {file_path}")
    assert file_path.exists(), f"File does not exist on disk: {file_path}"
    print(f"Physical file confirmed! Size: {file_path.stat().st_size} bytes")

    # 4. Test Firmware and PCB Work Logging
    print("\n--- Testing Firmware & PCB Work Logging ---")
    res_fw = await registry.dispatch("Log firmware: Implemented FreeRTOS ADC sampling task with DMA transfer")
    print(f"Firmware log response: {res_fw['response']}")
    res_pcb = await registry.dispatch("Log pcb: Verified 3.3V power rails, decoupling capacitors, and ground plane impedance")
    print(f"PCB log response: {res_pcb['response']}")
    
    logs = DB.get_work_logs(project_name="Fault_Analyser")
    print(f"Work logs in DB: {len(logs)}")
    assert len(logs) >= 2, "Work logs not saved"

    # 5. Test Work Status Overview
    print("\n--- Testing Work Status Summary ---")
    res_sum = await registry.dispatch("Show work status")
    print(f"Work Summary:\n{res_sum['response']}")
    assert "Projects" in res_sum['response'] and "Datasheet" in res_sum['response']

    print("\n=== ALL WORK, PCB & FIRMWARE AGENT TESTS PASSED WITH 100% SUCCESS! ===")

if __name__ == "__main__":
    asyncio.run(run_work_tests())
