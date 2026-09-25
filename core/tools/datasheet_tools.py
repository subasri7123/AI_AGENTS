# ==============================================================================
# OmniAgent Datasheet Automation Tools
# Search, Download, Ingestion, and Telegram Delivery
# ==============================================================================
import os
import httpx
import logging
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

from core.tools.base import BaseTool, RiskLevel
from core.processing.validators import file_validator, FileValidator
from core.knowledge.vault import knowledge_vault
from core.database import DB
from config import BASE_DIR, settings

logger = logging.getLogger("OmniAgent.Tools.Datasheets")

# Known direct manufacturer repository templates for precision
MANUFACTURER_CATALOG = {
    "esp32": {
        "component": "ESP32 Series",
        "manufacturer": "Espressif Systems",
        "url": "https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf",
        "description": "2.4 GHz Wi-Fi and Bluetooth combo MCU"
    },
    "esp32-s3": {
        "component": "ESP32-S3",
        "manufacturer": "Espressif Systems",
        "url": "https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf",
        "description": "Dual-core Xtensa LX7 MCU with vector instructions for AI"
    },
    "iis3dwb": {
        "component": "IIS3DWB",
        "manufacturer": "STMicroelectronics",
        "url": "https://www.st.com/resource/en/datasheet/iis3dwb.pdf",
        "description": "Ultra-wide bandwidth 3-axis digital vibration sensor"
    },
    "ina219": {
        "component": "INA219",
        "manufacturer": "Texas Instruments",
        "url": "https://www.ti.com/lit/ds/symlink/ina219.pdf",
        "description": "Zero-drift, bidirectional current/power monitor with I2C"
    }
}

# 1. Search Datasheet Tool
class SearchDatasheetInput(BaseModel):
    component: str = Field(..., description="Electronic component part number or name (e.g. ESP32-S3, IIS3DWB)")
    manufacturer: Optional[str] = Field("", description="Optional manufacturer filter")

class SearchDatasheetTool(BaseTool):
    name = "search_datasheet"
    description = "Search for verified electronic component datasheets from manufacturer archives"
    risk_level = RiskLevel.READ_ONLY
    input_model = SearchDatasheetInput

    async def execute(self, params: SearchDatasheetInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        key = params.component.lower().strip()
        results = []

        # 1. Check known high-accuracy catalog
        for comp_key, data in MANUFACTURER_CATALOG.items():
            if comp_key in key or key in comp_key:
                results.append(data)

        # 2. Check local database for previously downloaded datasheets
        local_matches = DB.get_datasheets()
        for ds in local_matches:
            if key in ds.get("part_number", "").lower() or key in ds.get("description", "").lower():
                results.append({
                    "component": ds.get("part_number"),
                    "manufacturer": "Local Vault",
                    "url": ds.get("file_path"),
                    "description": ds.get("description"),
                    "cached_locally": True,
                    "id": ds.get("id")
                })

        # 3. Default manufacturer search links if not specifically cataloged
        if not results:
            results.append({
                "component": params.component,
                "manufacturer": params.manufacturer or "Global Distributor Search",
                "url": f"https://www.alldatasheet.com/view.jsp?sField=0&sSearchword={params.component}",
                "description": f"Manufacturer archive query for {params.component}"
            })

        return {
            "status": "success",
            "component": params.component,
            "count": len(results),
            "results": results
        }

# 2. Fetch Datasheet Tool
class FetchDatasheetInput(BaseModel):
    url: str = Field(..., description="Direct URL to component datasheet PDF")
    component: str = Field(..., description="Component part number or name")
    project_name: Optional[str] = Field("Fault_Analyser", description="Associated engineering project")
    manufacturer: Optional[str] = Field("", description="Component manufacturer")

class FetchDatasheetTool(BaseTool):
    name = "fetch_datasheet"
    description = "Download, validate, hash, and index a component datasheet into Knowledge Vault"
    risk_level = RiskLevel.EXTERNAL  # Level 2 External
    input_model = FetchDatasheetInput
    timeout_seconds = 60.0

    async def execute(self, params: FetchDatasheetInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ctx = context or {}
        user_id = ctx.get("user_id", "default_user")

        clean_comp = FileValidator.sanitize_filename(params.component)
        filename = f"{clean_comp}_datasheet.pdf"
        dest_dir = BASE_DIR / "uploads" / "datasheets"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / filename

        # Download PDF with timeout
        logger.info(f"Downloading datasheet from {params.url}...")
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(params.url)
            if resp.status_code != 200:
                raise ValueError(f"Failed to download datasheet: HTTP {resp.status_code}")
            content = resp.content

        with open(dest_path, "wb") as f:
            f.write(content)

        # Validate downloaded PDF
        val = file_validator.validate(str(dest_path))
        if not val.valid:
            if os.path.exists(dest_path):
                os.remove(dest_path)
            raise ValueError(f"Downloaded file failed security validation: {val.error}")

        # Ingest into Knowledge Vault
        metadata = {
            "component": params.component,
            "manufacturer": params.manufacturer,
            "project_name": params.project_name,
            "source_url": params.url
        }
        vault_res = await knowledge_vault.ingest_document(str(dest_path), metadata=metadata, user_id=user_id)

        # Record in DB
        db_rec = DB.add_datasheet(
            project_name=params.project_name or "Fault_Analyser",
            part_number=params.component,
            description=f"{params.manufacturer} {params.component} Datasheet",
            file_name=filename,
            file_path=str(dest_path),
            file_size_kb=len(content) // 1024,
            source_url=params.url
        )

        return {
            "status": "ingested",
            "component": params.component,
            "filename": filename,
            "file_path": str(dest_path),
            "size_kb": len(content) // 1024,
            "vault_document_id": vault_res.get("id"),
            "chunks_indexed": vault_res.get("chunk_count"),
            "datasheet_id": db_rec.get("id")
        }

# 3. Deliver Datasheet Tool
class DeliverDatasheetInput(BaseModel):
    component: str = Field(..., description="Component part number or name")
    chat_id: Optional[str] = Field(None, description="Telegram chat ID for delivery")

class DeliverDatasheetTool(BaseTool):
    name = "deliver_datasheet"
    description = "Send a cached component datasheet PDF directly to user via Telegram"
    risk_level = RiskLevel.LOW_RISK
    input_model = DeliverDatasheetInput

    async def execute(self, params: DeliverDatasheetInput, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        target_chat = params.chat_id or settings.TELEGRAM_ALLOWED_CHAT_ID
        key = params.component.lower().strip()

        # Find file in DB
        datasheets = DB.get_datasheets()
        found = None
        for ds in datasheets:
            if key in ds.get("part_number", "").lower() or key in ds.get("file_name", "").lower():
                found = ds
                break

        if not found or not os.path.exists(found.get("file_path", "")):
            # Check uploads/datasheets folder
            dest_dir = BASE_DIR / "uploads" / "datasheets"
            for f in dest_dir.glob("*.pdf"):
                if key in f.name.lower():
                    found = {"file_path": str(f), "file_name": f.name}
                    break

        if not found or not os.path.exists(found.get("file_path", "")):
            return {
                "delivered": False,
                "error": f"Datasheet for '{params.component}' not found in local vault. Use fetch_datasheet first."
            }

        file_path = found["file_path"]

        # Deliver via Telegram if service active and chat_id known
        from bot.telegram_bot import telegram_service
        if telegram_service.app and telegram_service._running and target_chat:
            try:
                with open(file_path, "rb") as f:
                    await telegram_service.app.bot.send_document(
                        chat_id=target_chat,
                        document=f,
                        filename=os.path.basename(file_path),
                        caption=f"📄 **{params.component} Datasheet** from OmniAgent Vault."
                    )
                return {
                    "delivered": True,
                    "channel": "telegram",
                    "file_path": file_path,
                    "filename": os.path.basename(file_path)
                }
            except Exception as e:
                logger.error(f"Failed to send datasheet over Telegram: {e}")
                return {
                    "delivered": False,
                    "channel": "local",
                    "file_path": file_path,
                    "error": f"Telegram delivery error: {e}"
                }

        return {
            "delivered": True,
            "channel": "local_filesystem",
            "file_path": file_path,
            "filename": os.path.basename(file_path),
            "note": "Datasheet available in local vault (Telegram service idle)."
        }
