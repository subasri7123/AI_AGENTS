# ==============================================================================
# OmniAgent Schematic PDF Visual Analysis Engine (Gemini 2.0 Flash)
# ==============================================================================
import os
import io
import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional

from core.processing.validators import file_validator
from core.llm_adapter import LLMAdapter

logger = logging.getLogger("OmniAgent.Processing.Schematic")

ENGINEERING_DISCLAIMER = "Visual interpretation — verify against source schematic/hardware."

@dataclass
class PageAnalysis:
    page_number: int
    summary: str
    components: List[Dict[str, Any]] = field(default_factory=list)
    power_rails: List[Dict[str, Any]] = field(default_factory=list)
    nets: List[str] = field(default_factory=list)
    issues: List[Dict[str, Any]] = field(default_factory=list)
    raw_analysis: str = ""
    disclaimer: str = ENGINEERING_DISCLAIMER

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class SchematicAnalysis:
    filename: str
    page_count: int
    pages: List[PageAnalysis] = field(default_factory=list)
    components: List[Dict[str, Any]] = field(default_factory=list)
    power_rails: List[Dict[str, Any]] = field(default_factory=list)
    issues: List[Dict[str, Any]] = field(default_factory=list)
    summary: str = ""
    disclaimer: str = ENGINEERING_DISCLAIMER

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def format_report(self) -> str:
        lines = [
            f"⚡ **Schematic Analysis Report: `{self.filename}`**",
            f"📄 **Pages Analyzed**: {self.page_count}",
            f"\n### 📝 Executive Summary\n{self.summary}",
            "\n### 🧩 Components Identified"
        ]
        if self.components:
            for c in self.components[:15]:
                ref = c.get("ref", "Unknown")
                val = c.get("value", "")
                desc = c.get("description", "")
                pkg = c.get("package", "")
                lines.append(f"- **{ref}**: `{val}` {f'({pkg})' if pkg else ''} — {desc}")
            if len(self.components) > 15:
                lines.append(f"_...and {len(self.components) - 15} additional components._")
        else:
            lines.append("- No components explicitly cataloged.")

        lines.append("\n### ⚡ Power Rails & Decoupling")
        if self.power_rails:
            for r in self.power_rails:
                rail_name = r.get("rail", "Power Rail")
                notes = r.get("notes", "")
                caps = r.get("decoupling", "")
                lines.append(f"- **{rail_name}**: {notes} (Decoupling: {caps or 'None noted'})")
        else:
            lines.append("- Standard power rails.")

        lines.append("\n### ⚠️ Potential Issues & Design Checks")
        if self.issues:
            for iss in self.issues:
                sev = iss.get("severity", "WARNING").upper()
                icon = "🔴" if sev == "CRITICAL" else ("🟡" if sev == "WARNING" else "ℹ️")
                lines.append(f"- {icon} **[{sev}]** {iss.get('description', '')}\n  💡 *Recommendation*: {iss.get('recommendation', '')}")
        else:
            lines.append("- ✅ No glaring schematic design flaws visually detected.")

        lines.append(f"\n> ⚠️ **Disclaimer**: _{self.disclaimer}_")
        return "\n".join(lines)

@dataclass
class ComparisonResult:
    pdf1: str
    pdf2: str
    summary: str
    added_components: List[str] = field(default_factory=list)
    removed_components: List[str] = field(default_factory=list)
    modified_nets: List[str] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)
    disclaimer: str = ENGINEERING_DISCLAIMER

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def format_report(self) -> str:
        lines = [
            f"🔄 **Schematic Revision Comparison**",
            f"• **Base (Rev A)**: `{self.pdf1}`",
            f"• **Target (Rev B)**: `{self.pdf2}`\n",
            f"### 📋 Comparison Overview\n{self.summary}\n"
        ]
        if self.added_components:
            lines.append("### ➕ Added Components")
            for c in self.added_components:
                lines.append(f"- {c}")
        if self.removed_components:
            lines.append("\n### ➖ Removed Components")
            for c in self.removed_components:
                lines.append(f"- {c}")
        if self.modified_nets:
            lines.append("\n### 🔀 Modified Nets & Connections")
            for n in self.modified_nets:
                lines.append(f"- {n}")
        if self.issues:
            lines.append("\n### ⚠️ Identified Regressions / Warnings")
            for i in self.issues:
                lines.append(f"- {i}")

        lines.append(f"\n> ⚠️ **Disclaimer**: _{self.disclaimer}_")
        return "\n".join(lines)


class SchematicAnalyzer:
    """Enterprise visual schematic analysis engine powered by Gemini 2.0 Flash."""

    SCHEMATIC_SYSTEM_PROMPT = (
        "You are an expert Principal Hardware and Electronics Design Engineer. "
        "Analyze the provided electronics schematic diagram with surgical precision.\n"
        "Extract:\n"
        "1. Components: reference designators (U*, R*, C*, Q*, D*, J*), values, IC part numbers, packages, and functional blocks.\n"
        "2. Power Rails & Ground: identify voltage domains (+3.3V, +5V, VBUS, VBAT, VDD, GND) and decoupling capacitor placements.\n"
        "3. Net Topologies & Interfaces: SPI, I2C (check pull-ups), UART, USB (check TVS/damping resistors), Reset/Boot circuitry.\n"
        "4. Engineering Issues & Sanity Checks:\n"
        "   - Missing decoupling caps (e.g. 100nF ceramic near VDD pins, bulk 10uF on regulators)\n"
        "   - Missing pull-up/pull-down resistors (I2C SDA/SCL, active-low reset pins)\n"
        "   - Floating input pins, unprotected external connectors (missing TVS/ESD)\n"
        "   - Reverse polarity vulnerability\n\n"
        "Respond in structured JSON format with keys:\n"
        "{\n"
        "  \"summary\": \"Concise functional overview of this schematic sheet\",\n"
        "  \"components\": [{\"ref\": \"U1\", \"value\": \"ESP32-WROOM-32E\", \"package\": \"Module\", \"description\": \"Main MCU\"}],\n"
        "  \"power_rails\": [{\"rail\": \"+3.3V\", \"notes\": \"Regulated from LDO\", \"decoupling\": \"10uF + 100nF present\"}],\n"
        "  \"nets\": [\"+3V3\", \"GND\", \"ESP_EN\", \"I2C_SDA\", \"I2C_SCL\"],\n"
        "  \"issues\": [{\"severity\": \"WARNING|CRITICAL|INFO\", \"description\": \"...\", \"recommendation\": \"...\"}]\n"
        "}\n"
        "If you cannot output pure JSON, output structured markdown with those clear headers."
    )

    def __init__(self, render_dpi: int = 180):
        self.render_dpi = render_dpi

    def render_pdf_page_to_png(self, file_path: str, page_num: int = 0) -> bytes:
        """Renders a single PDF page to high-res PNG bytes."""
        import fitz
        doc = fitz.open(file_path)
        try:
            if page_num >= len(doc):
                raise IndexError(f"Page {page_num} out of bounds (total {len(doc)})")
            page = doc[page_num]
            pix = page.get_pixmap(dpi=self.render_dpi)
            return pix.tobytes("png")
        finally:
            doc.close()

    async def _analyze_page(
        self,
        image_bytes: bytes,
        page_num: int,
        context: Optional[str] = None
    ) -> PageAnalysis:
        """Sends rendered schematic sheet image to Gemini Vision."""
        prompt = (
            f"Analyze schematic sheet (Page {page_num + 1}). "
            f"Project Context: {context or 'Embedded Hardware Design'}. "
            "Identify all active/passive components, power rails, decoupling adequacy, and potential connection errors."

        )

        response_text = await LLMAdapter.generate_vision_response(
            prompt=prompt,
            image_bytes=image_bytes,
            mime_type="image/png",
            system_prompt=self.SCHEMATIC_SYSTEM_PROMPT
        )

        summary = ""
        components = []
        power_rails = []
        nets = []
        issues = []

        try:
            clean_text = response_text.strip()
            if "```json" in clean_text:
                clean_text = clean_text.split("```json")[1].split("```")[0].strip()
            elif "```" in clean_text:
                clean_text = clean_text.split("```")[1].split("```")[0].strip()

            parsed = json.loads(clean_text)
            summary = parsed.get("summary", "")
            components = parsed.get("components", [])
            power_rails = parsed.get("power_rails", [])
            nets = parsed.get("nets", [])
            issues = parsed.get("issues", [])
        except Exception:
            summary = response_text[:300].strip() + ("..." if len(response_text) > 300 else "")

        return PageAnalysis(
            page_number=page_num + 1,
            summary=summary,
            components=components,
            power_rails=power_rails,
            nets=nets,
            issues=issues,
            raw_analysis=response_text,
            disclaimer=ENGINEERING_DISCLAIMER
        )

    async def analyze(
        self,
        pdf_path: str,
        project_context: Optional[str] = None,
        max_pages: int = 5
    ) -> SchematicAnalysis:
        """End-to-end multi-page schematic analysis pipeline."""
        val = file_validator.validate(pdf_path)
        if not val.valid:
            raise ValueError(f"Schematic PDF validation failed: {val.error}")

        import fitz
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        pages_to_process = min(total_pages, max_pages)
        doc.close()

        page_analyses: List[PageAnalysis] = []
        all_components: List[Dict[str, Any]] = []
        all_power_rails: List[Dict[str, Any]] = []
        all_issues: List[Dict[str, Any]] = []
        all_summaries: List[str] = []

        for p_idx in range(pages_to_process):
            img_bytes = self.render_pdf_page_to_png(pdf_path, p_idx)
            page_res = await self._analyze_page(img_bytes, p_idx, project_context)
            page_analyses.append(page_res)

            all_components.extend(page_res.components)
            all_power_rails.extend(page_res.power_rails)
            all_issues.extend(page_res.issues)
            if page_res.summary:
                all_summaries.append(f"Page {p_idx + 1}: {page_res.summary}")

        seen_refs = set()
        dedup_components = []
        for c in all_components:
            ref = c.get("ref")
            if ref and ref not in seen_refs:
                seen_refs.add(ref)
                dedup_components.append(c)

        final_summary = "\n".join(all_summaries) if all_summaries else f"Schematic containing {total_pages} page(s)."

        return SchematicAnalysis(
            filename=os.path.basename(pdf_path),
            page_count=total_pages,
            pages=page_analyses,
            components=dedup_components,
            power_rails=all_power_rails,
            issues=all_issues,
            summary=final_summary,
            disclaimer=ENGINEERING_DISCLAIMER
        )

    async def compare_schematics(
        self,
        pdf1_path: str,
        pdf2_path: str,
        page_num: int = 0
    ) -> ComparisonResult:
        """Compares two schematic revisions visually using Gemini Vision."""
        v1 = file_validator.validate(pdf1_path)
        v2 = file_validator.validate(pdf2_path)
        if not v1.valid or not v2.valid:
            raise ValueError(f"Invalid PDF inputs: {v1.error or v2.error}")

        img1_bytes = self.render_pdf_page_to_png(pdf1_path, page_num)
        img2_bytes = self.render_pdf_page_to_png(pdf2_path, page_num)

        compare_prompt = (
            "You are comparing two revisions of an electronics schematic sheet.\n"
            "Image 1 is Revision A (Original). Image 2 is Revision B (Updated).\n"
            "Identify:\n"
            "1. Added components or circuits\n"
            "2. Removed components or nets\n"
            "3. Modified connections, changed component values, or adjusted pull-up/decoupling values\n"
            "4. Any potential design regressions or new safety issues introduced\n\n"
            "Respond in JSON format with keys:\n"
            "{\"summary\": \"...\", \"added_components\": [...], \"removed_components\": [...], \"modified_nets\": [...], \"issues\": [...]}"
        )

        response = await LLMAdapter.generate_vision_response(
            prompt=compare_prompt,
            images=[
                {"bytes": img1_bytes, "mime_type": "image/png"},
                {"bytes": img2_bytes, "mime_type": "image/png"}
            ],
            system_prompt="You are a meticulous PCB/hardware design reviewer conducting revision diffs."
        )

        summary = response[:300]
        added = []
        removed = []
        modified = []
        issues = []

        try:
            clean = response.strip()
            if "```json" in clean:
                clean = clean.split("```json")[1].split("```")[0].strip()
            elif "```" in clean:
                clean = clean.split("```")[1].split("```")[0].strip()
            parsed = json.loads(clean)
            summary = parsed.get("summary", summary)
            added = parsed.get("added_components", [])
            removed = parsed.get("removed_components", [])
            modified = parsed.get("modified_nets", [])
            issues = parsed.get("issues", [])
        except Exception:
            pass

        return ComparisonResult(
            pdf1=os.path.basename(pdf1_path),
            pdf2=os.path.basename(pdf2_path),
            summary=summary,
            added_components=added,
            removed_components=removed,
            modified_nets=modified,
            issues=issues,
            disclaimer=ENGINEERING_DISCLAIMER
        )

schematic_analyzer = SchematicAnalyzer()
