# ==============================================================================
# Phase 10: Multimodal PDF Processing Pipeline Tests
# ==============================================================================
import os
import io
import pytest
import tempfile
from PIL import Image, ImageDraw, ImageFont
import fitz  # PyMuPDF

from core.processing.validators import file_validator, FileValidator
from core.processing.pdf_processor import pdf_processor
from core.knowledge.vault import knowledge_vault
from core.db.engine import init_pg_tables

@pytest.mark.asyncio
async def test_file_validator():
    # 1. Allowed text file
    with tempfile.NamedTemporaryFile("w+", suffix=".txt", delete=False) as f:
        f.write("Valid text content")
        f_path = f.name
    try:
        val = file_validator.validate(f_path)
        assert val.valid is True
        assert val.mime_type == "text/plain"
    finally:
        os.remove(f_path)

    # 2. Non-existent file
    val_missing = file_validator.validate("/tmp/definitely_missing_file_xyz_123.pdf")
    assert val_missing.valid is False
    assert "does not exist" in val_missing.error

    # 3. Path traversal sanitization
    sanitized = FileValidator.sanitize_filename("../../etc/passwd")
    assert ".." not in sanitized
    assert "/" not in sanitized
    assert sanitized == "passwd"

    # 4. Disallowed extension
    with tempfile.NamedTemporaryFile("w+", suffix=".exe", delete=False) as f:
        f.write("Binary content")
        exe_path = f.name
    try:
        val_exe = file_validator.validate(exe_path)
        assert val_exe.valid is False
        assert "not permitted" in val_exe.error
    finally:
        os.remove(exe_path)

def test_ocr_processing():
    # Generate an in-memory image with clear text
    img = Image.new("RGB", (300, 100), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 35), "TEST_COMPONENT_INA219", fill="black")
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format="PNG")
    raw_bytes = img_byte_arr.getvalue()

    extracted_ocr = pdf_processor.ocr_image(raw_bytes)
    assert "INA219" in extracted_ocr or "TEST" in extracted_ocr

@pytest.mark.asyncio
async def test_full_pdf_pipeline_and_indexing():
    await init_pg_tables()

    # Create a real 2-page test PDF via PyMuPDF
    doc = fitz.open()
    page1 = doc.new_page()
    page1.insert_text((50, 70), "INA219 High-Side Current & Power Sensor Datasheet\nOperating Voltage: 0V to 26V\nI2C Address: 0x40.")
    page2 = doc.new_page()
    page2.insert_text((50, 70), "Pin Descriptions:\nPin 1: IN+ (Bus Voltage Input)\nPin 2: IN- (Shunt Resistor Input)\nDecoupling: 0.1uF ceramic.")
    
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name
    doc.save(pdf_path)
    doc.close()

    try:
        # 1. Page rendering
        rendered = pdf_processor.render_pages_to_images(pdf_path)
        assert len(rendered) == 2
        assert rendered[0].startswith(b"\x89PNG")

        # 2. End-to-end processing & vault indexing
        res = await pdf_processor.process(
            file_path=pdf_path,
            user_id="test_engineer",
            project_name="Fault_Analyser",
            component="INA219",
            manufacturer="Texas Instruments"
        )
        assert res["status"] == "success"
        assert res["page_count"] == 2
        assert res["document_id"] is not None
        assert "INA219" in res["text_preview"]

        # 3. Verify RAG retrieval from Knowledge Vault
        search_res = await knowledge_vault.search("What is the operating voltage of INA219?", project_name="Fault_Analyser")
        assert len(search_res) > 0
        assert any("26V" in r["content"] or "INA219" in r["content"] for r in search_res)

    finally:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)
