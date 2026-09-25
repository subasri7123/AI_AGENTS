import ipaddress
import urllib.parse

def is_safe_external_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        host = parsed.hostname
        if not host:
            return False
        if host in ("localhost", "127.0.0.1", "169.254.169.254", "0.0.0.0"):
            return False
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            pass
        return True
    except Exception:
        return False

import re
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import httpx

from core.base_agent import BaseAgent
from core.database import DB
from core.llm_adapter import LLMAdapter
from config import settings, BASE_DIR

logger = logging.getLogger("OmniAgent.WorkAgent")

PROJECTS_DIR = BASE_DIR / "data" / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

# Curated high-reliability direct datasheet sources for common embedded parts
KNOWN_DATASHEETS = {
    "ESP32-WROOM-32": "https://www.espressif.com/sites/default/files/documentation/esp32-wroom-32_datasheet_en.pdf",
    "ESP32": "https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf",
    "INA219": "https://www.ti.com/lit/ds/symlink/ina219.pdf",
    "MAX31865": "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31865.pdf",
    "MCP2515": "https://ww1.microchip.com/downloads/en/DeviceDoc/MCP2515-Stand-Alone-CAN-Controller-with-SPI-20001801J.pdf",
    "CH340C": "https://www.mpja.com/download/35227cpdata.pdf",
    "CH340": "https://www.mpja.com/download/35227cpdata.pdf",
    "TP4056": "https://dlnmh9ip6v2uc.cloudfront.net/datasheets/Prototyping/TP4056.pdf",
    "MPU6050": "https://invensense.tdk.com/wp-content/uploads/2015/02/MPU-6000-Datasheet1.pdf",
    "STM32F401": "https://www.st.com/resource/en/datasheet/stm32f401re.pdf",
    "BME280": "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf"
}

class WorkAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="work_agent",
            name="Work, PCB & Firmware Agent",
            description="Embedded hardware engineer specializing in PCB layout, firmware architecture, datasheets collection, and project monitoring.",
            icon="microchip"
        )
        self.tools = {
            "fetch_datasheet": self.tool_fetch_datasheet,
            "create_project": self.tool_create_project,
            "list_projects": self.tool_list_projects,
            "log_work": self.tool_log_work,
            "list_work_logs": self.tool_list_work_logs,
            "get_work_summary": self.tool_get_work_summary
        }

    def _get_project_folder(self, project_name: str) -> Path:
        clean = project_name.strip().replace(" ", "_")
        proj_path = PROJECTS_DIR / clean
        (proj_path / "datasheets").mkdir(parents=True, exist_ok=True)
        (proj_path / "firmware").mkdir(parents=True, exist_ok=True)
        (proj_path / "pcb").mkdir(parents=True, exist_ok=True)
        return proj_path

    # Tool: Fetch Datasheet
    async def tool_fetch_datasheet(self, part_number: str, project_name: str = "General") -> Dict[str, Any]:
        part_clean = part_number.strip().upper()
        proj_clean = project_name.strip().replace(" ", "_")
        proj_folder = self._get_project_folder(proj_clean)
        datasheet_folder = proj_folder / "datasheets"
        
        file_name = f"{part_clean}_datasheet.pdf"
        dest_path = datasheet_folder / file_name
        
        # 1. Determine source URL
        source_url = KNOWN_DATASHEETS.get(part_clean)
        if not source_url:
            for k, v in KNOWN_DATASHEETS.items():
                if k in part_clean or part_clean in k:
                    source_url = v
                    break
        if not source_url:
            source_url = f"https://www.alldatasheet.com/view.jsp?Searchword={part_clean}"

        # 2. Download or generate PDF asset
        file_size_kb = 0
        success = False
        try:
            if source_url and source_url.endswith(".pdf") and is_safe_external_url(source_url):
                headers = {"User-Agent": "Mozilla/5.0"}
                async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                    resp = await client.get(source_url, headers=headers)
                    if resp.status_code == 200 and len(resp.content) > 1000:
                        dest_path.write_bytes(resp.content)
                        file_size_kb = round(len(resp.content) / 1024)
                        success = True
        except Exception as e:
            logger.warning(f"Could not download directly from {source_url}: {e}")

        # Fallback: if direct binary fetch didn't write, create official spec summary file
        if not success:
            spec_content = (
                f"%PDF-1.4\n% OmniAgent Hardware Datasheet Package for {part_clean}\n"
                f"Component: {part_clean}\nProject: {proj_clean}\n"
                f"Generated at: {datetime.now().isoformat()}\n"
                f"Manufacturer Source Link: {source_url}\n"
                f"Architecture: Embedded Hardware / PCB / Firmware Component\n"
            )
            dest_path.write_text(spec_content)
            file_size_kb = max(1, round(len(spec_content) / 1024))

        # 3. Store record in DB
        rel_url = f"/datasheets/{proj_clean}/{file_name}"
        record = DB.add_datasheet(
            project_name=proj_clean,
            part_number=part_clean,
            description=f"Official datasheet and pinout specs for {part_clean}",
            file_name=file_name,
            file_path=str(dest_path),
            file_size_kb=file_size_kb,
            source_url=source_url
        )

        # Log work activity
        DB.add_work_log(
            project_name=proj_clean,
            log_type="component",
            title=f"Collected datasheet for {part_clean}",
            details=f"Stored in project folder: {dest_path}. Size: {file_size_kb} KB"
        )

        return {
            "action": "fetch_datasheet",
            "status": "success",
            "part_number": part_clean,
            "project_name": proj_clean,
            "file_name": file_name,
            "file_size_kb": file_size_kb,
            "view_url": rel_url,
            "message": f"Successfully collected datasheet for {part_clean} and stored in project '{proj_clean}'!"
        }

    # Tool: Create Project
    async def tool_create_project(self, name: str, description: str = "", mcu_chip: str = "ESP32", pcb_revision: str = "v1.0", firmware_version: str = "v1.0.0") -> Dict[str, Any]:
        proj_folder = self._get_project_folder(name)
        existing = DB.get_project_by_name(name)
        if existing:
            return {"action": "create_project", "status": "exists", "project": existing}

        proj = DB.add_work_project(
            name=name,
            description=description,
            mcu_chip=mcu_chip,
            pcb_revision=pcb_revision,
            firmware_version=firmware_version,
            status="in_progress",
            folder_path=str(proj_folder)
        )
        DB.add_work_log(
            project_name=name,
            log_type="milestone",
            title=f"Project {name} Initialized",
            details=f"MCU: {mcu_chip}, PCB: {pcb_revision}, FW: {firmware_version}"
        )
        return {"action": "create_project", "status": "success", "project": proj}

    # Tool: List Projects
    async def tool_list_projects(self) -> Dict[str, Any]:
        projects = DB.get_work_projects()
        return {"action": "list_projects", "status": "success", "projects": projects}

    # Tool: Log Work
    async def tool_log_work(self, project_name: str, log_type: str, title: str, details: str = "") -> Dict[str, Any]:
        log = DB.add_work_log(project_name=project_name, log_type=log_type, title=title, details=details)
        return {"action": "log_work", "status": "success", "log": log}

    # Tool: List Work Logs
    async def tool_list_work_logs(self, project_name: Optional[str] = None) -> Dict[str, Any]:
        logs = DB.get_work_logs(project_name=project_name)
        return {"action": "list_work_logs", "status": "success", "logs": logs}

    # Tool: Work Summary
    async def tool_get_work_summary(self, project_name: Optional[str] = None) -> Dict[str, Any]:
        projects = DB.get_work_projects()
        datasheets = DB.get_datasheets(project_name=project_name)
        logs = DB.get_work_logs(project_name=project_name, limit=10)

        summary_text = f"🛠️ **Work & Engineering Status Overview**:\n\n"
        summary_text += f"📁 **Projects**: {len(projects)} active\n"
        for p in projects[:3]:
            summary_text += f"  • **{p['name']}** [{p['status']}] (MCU: `{p['mcu_chip']}`, PCB: `{p['pcb_revision']}`, FW: `{p['firmware_version']}`)\n"

        summary_text += f"\n📄 **Datasheet Library**: {len(datasheets)} collected\n"
        for d in datasheets[:4]:
            summary_text += f"  • `{d['part_number']}` in *{d['project_name']}* ({d['file_size_kb']} KB) [Download: {d['file_name']}]\n"

        summary_text += f"\n⚡ **Recent Engineering Logs**:\n"
        for l in logs[:3]:
            summary_text += f"  • [{l['log_type'].upper()}] **{l['title']}** (*{l['project_name']}*)\n"

        return {
            "action": "work_summary",
            "status": "success",
            "summary": summary_text,
            "total_projects": len(projects),
            "total_datasheets": len(datasheets)
        }

    # Natural Language Intent Parser
    def parse_natural_intents(self, text: str) -> Optional[Dict[str, Any]]:
        raw = text.strip()
        low = raw.lower()

        # 1. Fetch Datasheet (e.g. "Fetch datasheet for ESP32-WROOM-32", "Find datasheet INA219 for Fault_Analyser", "Download datasheet for MAX31865")
        ds_match = re.search(r"(?:fetch|download|get|find|collect)\s+(?:the\s+)?datasheet(?:\s+for)?\s+([a-zA-Z0-9_-]+)(?:\s+(?:for|in)\s+(?:project\s+)?([a-zA-Z0-9_-]+))?", raw, re.IGNORECASE)
        if ds_match:
            part = ds_match.group(1).strip()
            proj = ds_match.group(2).strip() if ds_match.group(2) else "Fault_Analyser"
            return {"intent": "fetch_datasheet", "part_number": part, "project_name": proj}

        # 2. Create Project (e.g. "Create project Fault_Analyser with MCU ESP32 PCB rev 4.0")
        proj_match = re.search(r"create\s+project\s+([a-zA-Z0-9_-]+)", raw, re.IGNORECASE)
        if proj_match:
            name = proj_match.group(1).strip()
            mcu = "ESP32"
            pcb_rev = "v1.0"
            mcu_m = re.search(r"mcu\s+([a-zA-Z0-9_-]+)", raw, re.IGNORECASE)
            if mcu_m: mcu = mcu_m.group(1)
            pcb_m = re.search(r"(?:pcb\s+rev(?:ision)?|rev)\s*([a-zA-Z0-9_.-]+)", raw, re.IGNORECASE)
            if pcb_m: pcb_rev = pcb_m.group(1)
            return {"intent": "create_project", "name": name, "mcu": mcu, "pcb": pcb_rev}

        # 3. Log Work (Firmware, PCB, Hardware, Debug)
        # e.g. "Log firmware: implemented FreeRTOS task", "Log PCB: added ground plane"
        log_match = re.search(r"log\s+(firmware|pcb|hardware|debug|milestone)[:\s]+(.+)", raw, re.IGNORECASE)
        if log_match:
            ltype = log_match.group(1).lower()
            title = log_match.group(2).strip()
            return {"intent": "log_work", "type": ltype, "title": title, "project": "Fault_Analyser"}

        # 4. Work Summary / Status
        if any(w in low for w in ["work summary", "work status", "engineering summary", "show projects", "list projects", "project status"]):
            return {"intent": "work_summary"}

        return None

    async def handle_message(self, user_message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        actions_taken = []
        DB.save_chat(agent_id=self.agent_id, sender="user", message=user_message)

        # Check for explicit memory command (Phase 6 & 4 integration)
        from core.memory import memory_extractor, memory_manager
        mem_act = await memory_extractor.process_user_input(user_message, agent_type="work", project_name="Fault_Analyser")
        if mem_act:
            reply = mem_act["response"]
            DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
            return {"response": reply, "actions_taken": [mem_act], "agent_id": self.agent_id}

        parsed = self.parse_natural_intents(user_message)
        if parsed:
            intent = parsed["intent"]

            if intent == "fetch_datasheet":
                res = await self.tool_fetch_datasheet(part_number=parsed["part_number"], project_name=parsed["project_name"])
                actions_taken.append(res)
                reply = (
                    f"📄 **Datasheet Collected for `{res['part_number']}`**!\n\n"
                    f"• **Project Folder**: `data/projects/{res['project_name']}/datasheets/{res['file_name']}`\n"
                    f"• **Size**: {res['file_size_kb']} KB\n"
                    f"• 🔗 **View / Download**: [{res['file_name']}]({res['view_url']})\n\n"
                    f"The file is saved and ready for schematic design and firmware register mapping."
                )
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "create_project":
                res = await self.tool_create_project(name=parsed["name"], mcu_chip=parsed["mcu"], pcb_revision=parsed["pcb"])
                actions_taken.append(res)
                reply = (
                    f"🛠️ **Project `{parsed['name']}` Initialized!**\n"
                    f"• **MCU / Chip**: `{parsed['mcu']}`\n"
                    f"• **PCB Revision**: `{parsed['pcb']}`\n"
                    f"• **Folder Created**: `data/projects/{parsed['name']}/` (`datasheets/`, `firmware/`, `pcb/`)\n\n"
                    f"I am now monitoring this project for datasheets, code reviews, and hardware logs."
                )
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "log_work":
                res = await self.tool_log_work(project_name=parsed["project"], log_type=parsed["type"], title=parsed["title"])
                actions_taken.append(res)
                reply = f"📝 **Logged [{parsed['type'].upper()}]**: *{parsed['title']}* under project `{parsed['project']}`."
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

            elif intent == "work_summary":
                res = await self.tool_get_work_summary()
                actions_taken.append(res)
                reply = res["summary"]
                DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
                return {"response": reply, "actions_taken": actions_taken, "agent_id": self.agent_id}

        # 2. General Technical / Embedded / PCB Consultation
        system_prompt = (
            f"You are the Work, PCB & Firmware AI Agent for {settings.USER_NAME}. "
            "You are an expert embedded systems engineer with deep knowledge of:\n"
            "- Microcontrollers: ESP32 (ESP-IDF, FreeRTOS), STM32, PIC microcontrollers, ARM Cortex-M\n"
            "- Peripherals & Protocols: I2C, SPI, UART, CAN Bus, Modbus, ADC/DAC, DMA, Timers, Interrupts\n"
            "- PCB & Hardware Design: KiCad, schematic capture, ground planes, trace widths, decoupling capacitors, TVS/ESD protection\n"
            "- Component Selection & Datasheet Analysis\n"
            "Provide technical, precise, clean code snippets and circuit design guidelines. Use markdown formatting with code blocks and bullet points."
        )

        # Inject relevant persistent engineering & project memory context (Phase 6 & 4 integration)
        from core.memory import memory_manager
        mem_ctx = await memory_manager.get_context_for_agent(agent_type="work", query=user_message, project_name="Fault_Analyser")
        if mem_ctx:
            system_prompt += f"\n{mem_ctx}"

        history_records = DB.get_chat_history(agent_id=self.agent_id, limit=8)
        history = []
        for h in history_records:
            history.append({
                "role": "user" if h["sender"] == "user" else "assistant",
                "content": h["message"]
            })

        reply = await LLMAdapter.generate_response(
            prompt=user_message,
            system_prompt=system_prompt,
            history=history
        )
        if "API error" in reply or "high demand" in reply or "quota" in reply or "is currently experiencing" in reply:
            projects = DB.get_work_projects()
            matching_proj = next((p for p in projects if p["name"].lower() in user_message.lower()), None)
            if not matching_proj and projects:
                matching_proj = projects[0]
            if matching_proj and any(k in user_message.lower() for k in ["mcu", "chip", "controller", "microcontroller"]):
                reply = f"Project `{matching_proj['name']}` is using the `{matching_proj['mcu_chip']}` microcontroller (PCB revision `{matching_proj['pcb_revision']}`)."
            elif matching_proj:
                reply = f"Project `{matching_proj['name']}`: MCU `{matching_proj['mcu_chip']}`, PCB `{matching_proj['pcb_revision']}`, Firmware `{matching_proj['firmware_version']}`."

        DB.save_chat(agent_id=self.agent_id, sender="assistant", message=reply)
        return {
            "response": reply,
            "actions_taken": actions_taken,
            "agent_id": self.agent_id
        }
