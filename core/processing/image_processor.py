# ==============================================================================
# OmniAgent Multimodal Image Processing & Hardware Vision Pipeline
# ==============================================================================
import io
import os
import logging
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional
from PIL import Image

from core.processing.validators import file_validator, FileValidator
from core.llm_adapter import LLMAdapter

logger = logging.getLogger("OmniAgent.Processing.Image")

ENGINEERING_DISCLAIMER = """---
⚠️ **Visual interpretation — verify against source schematic/hardware before implementation.**
This analysis is AI-generated from visual content. Always cross-check with:
1. Original KiCad/Altium source files (highest authority)
2. Official datasheets
3. Direct hardware measurement
Do not use this interpretation as the sole basis for production decisions."""

@dataclass
class ImageAnalysis:
    filename: Optional[str] = None
    mime_type: str = "image/png"
    size_bytes: int = 0
    dimensions: tuple = (0, 0)
    ocr_text: str = ""
    visual_analysis: str = ""
    query: Optional[str] = None
    components_detected: List[str] = field(default_factory=list)
    anomalies: List[str] = field(default_factory=list)
    disclaimer: str = ENGINEERING_DISCLAIMER

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def format_report(self) -> str:
        lines = [
            f"🔍 **Visual Inspection & Hardware Analysis**",
            f"• **Dimensions**: {self.dimensions[0]}x{self.dimensions[1]} px | **Size**: {self.size_bytes // 1024} KB"
        ]
        if self.query:
            lines.append(f"• **Inquiry**: \"{self.query}\"")

        if self.ocr_text:
            lines.append(f"\n### 🔤 Detected Text & Markings\n`{self.ocr_text[:300]}`")

        lines.append(f"\n### 🔬 Visual Findings\n{self.visual_analysis}")

        if self.components_detected:
            lines.append("\n### 🏷️ Identified Parts / Packages")
            for c in self.components_detected:
                lines.append(f"- {c}")

        if self.anomalies:
            lines.append("\n### ⚠️ Visual Anomalies / Assembly Flags")
            for a in self.anomalies:
                lines.append(f"- 🔴 {a}")

        lines.append(f"\n{self.disclaimer}")
        return "\n".join(lines)


class ImageProcessor:
    """Multimodal image processing engine supporting OCR, component recognition, and PCB inspection."""

    MAX_DIMENSION = 2048  # Scale down large photos for optimal Gemini latency

    ENGINEERING_SYSTEM_PROMPT = (
        "You are an expert Hardware Quality Engineer and Electronics Diagnostic Specialist. "
        "Analyze the provided image with high technical acumen.\n"
        "- If it is a PCB or circuit board: inspect component placement, solder joints (solder bridges, insufficient solder, tombstoning), polarities (diodes, electrolytic caps, IC pin 1 dot), traces, and connector pins.\n"
        "- If it is an electronic component: read IC package markings/laser etchings, identify package footprint (e.g. QFN-32, SOIC-8, SOT-23, 0805), pin pitch, and manufacturer logo.\n"
        "- If it is test equipment (oscilloscope, multimeter, logic analyzer): read voltages, frequency, waveforms, and measurement scales.\n"
        "Provide direct, actionable engineering observations."
    )

    def __init__(self):
        pass

    def validate_image_bytes(self, image_bytes: bytes) -> tuple[bool, str, tuple]:
        """Validates that bytes form a legitimate image."""
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()
            img = Image.open(io.BytesIO(image_bytes))
            return True, img.format.lower(), img.size
        except Exception as e:
            return False, str(e), (0, 0)

    def preprocess_image(self, image_bytes: bytes) -> bytes:
        """Resizes oversized images and ensures clean RGB format for vision models."""
        try:
            img = Image.open(io.BytesIO(image_bytes))
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")

            width, height = img.size
            if max(width, height) > self.MAX_DIMENSION:
                scale = self.MAX_DIMENSION / max(width, height)
                new_size = (int(width * scale), int(height * scale))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
                logger.info(f"Resized image from {width}x{height} to {new_size}")

            out = io.BytesIO()
            img.save(out, format="JPEG", quality=90)
            return out.getvalue()
        except Exception as e:
            logger.warning(f"Image preprocessing fallback to raw bytes: {e}")
            return image_bytes

    async def ocr(self, image_bytes: bytes) -> str:
        """Extracts silkscreen, component laser etchings, and text via Tesseract OCR."""
        try:
            import pytesseract
            img = Image.open(io.BytesIO(image_bytes))
            text = pytesseract.image_to_string(img)
            return text.strip()
        except Exception as e:
            logger.info(f"PyTesseract OCR not available or failed: {e}")
            return ""

    async def visual_analysis(self, image_bytes: bytes, query: Optional[str] = None) -> str:
        """Performs multimodal engineering visual analysis via Gemini 2.0 Flash."""
        prompt = query or "Analyze this hardware image. Identify all components, packages, pin 1 orientations, and any defects or anomalies."
        return await LLMAdapter.generate_vision_response(
            prompt=prompt,
            image_bytes=image_bytes,
            mime_type="image/jpeg",
            system_prompt=self.ENGINEERING_SYSTEM_PROMPT
        )

    async def compare_images(self, img1_bytes: bytes, img2_bytes: bytes, query: Optional[str] = None) -> str:
        """Compares two hardware images (e.g. Golden Board vs Tested Unit, or Rev A vs Rev B)."""
        prompt = query or (
            "Compare Image 1 (Reference / Golden Board) and Image 2 (Unit Under Test / Revision B). "
            "Identify all differences in assembly, missing components, altered jumper positions, or physical defects."
        )

        prep1 = self.preprocess_image(img1_bytes)
        prep2 = self.preprocess_image(img2_bytes)

        res = await LLMAdapter.generate_vision_response(
            prompt=prompt,
            images=[
                {"bytes": prep1, "mime_type": "image/jpeg"},
                {"bytes": prep2, "mime_type": "image/jpeg"}
            ],
            system_prompt="You are a Quality Assurance engineer comparing reference hardware against a test unit."
        )
        return f"{res}\n\n> ⚠️ **Disclaimer**: _{ENGINEERING_DISCLAIMER}_"

    async def process(
        self,
        image_bytes: bytes,
        query: Optional[str] = None,
        filename: Optional[str] = None
    ) -> ImageAnalysis:
        """Full pipeline: Validation -> Preprocessing -> OCR -> Multimodal Gemini Vision."""
        is_valid, fmt_or_err, dims = self.validate_image_bytes(image_bytes)
        if not is_valid:
            raise ValueError(f"Image validation failed: {fmt_or_err}")

        # Optimize image
        processed_bytes = self.preprocess_image(image_bytes)

        # 1. OCR (non-blocking)
        ocr_text = await self.ocr(processed_bytes)

        # 2. Vision LLM
        v_analysis = await self.visual_analysis(processed_bytes, query=query)

        # 3. Simple heuristic tag extraction from analysis
        components_detected = []
        for line in v_analysis.split("\n"):
            line_s = line.strip()
            if any(k in line_s.lower() for k in ["resistor", "capacitor", "ic", "mcu", "qfn", "soic", "sot", "diode", "esp32"]):
                if len(line_s) < 80 and ("-" in line_s or ":" in line_s or "*" in line_s):
                    clean_line = line_s.lstrip("-* ").strip()
                    if clean_line and clean_line not in components_detected:
                        components_detected.append(clean_line)

        return ImageAnalysis(
            filename=filename,
            mime_type=f"image/{fmt_or_err}",
            size_bytes=len(image_bytes),
            dimensions=dims,
            ocr_text=ocr_text,
            visual_analysis=v_analysis,
            query=query,
            components_detected=components_detected[:10],
            anomalies=[],
            disclaimer=ENGINEERING_DISCLAIMER
        )

image_processor = ImageProcessor()
