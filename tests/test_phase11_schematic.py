# ==============================================================================
# Phase 11: Schematic PDF Visual Analysis Tests
# ==============================================================================
import os
import pytest
import tempfile
import fitz

from core.processing.schematic_analyzer import (
    SchematicAnalyzer, 
    schematic_analyzer, 
    SchematicAnalysis, 
    PageAnalysis, 
    ComparisonResult,
    ENGINEERING_DISCLAIMER
)

def create_mock_schematic_pdf(filepath: str, title: str = "Power & MCU Sheet"):
    doc = fitz.open()
    # Sheet 1
    page1 = doc.new_page(width=842, height=595)  # A4 Landscape
    page1.insert_text((50, 50), f"PROJECT: FAULT_ANALYSER\nSHEET: {title}", fontsize=14)
    page1.insert_text((50, 100), "U1: ESP32-WROOM-32E (MCU)\nC1: 100nF VDD Decoupling\nC2: 10uF Bulk\nR1: 10k EN Pull-up", fontsize=10)
    page1.insert_text((50, 200), "POWER RAILS: +3.3V, +5V, GND\nI2C: SDA=IO21, SCL=IO22 (R2, R3 = 4.7k pullups)", fontsize=10)
    # Sheet 2
    page2 = doc.new_page(width=842, height=595)
    page2.insert_text((50, 50), "SHEET 2: Sensor & Analog Front-End", fontsize=14)
    page2.insert_text((50, 100), "U2: IIS3DWB Wideband Accelerometer\nSPI Interface: SCK=IO18, MISO=IO19, MOSI=IO23, CS=IO5", fontsize=10)
    doc.save(filepath)
    doc.close()

def test_schematic_render():
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name
    try:
        create_mock_schematic_pdf(pdf_path)
        img_bytes = schematic_analyzer.render_pdf_page_to_png(pdf_path, 0)
        assert img_bytes.startswith(b"\x89PNG")
        assert len(img_bytes) > 1000
    finally:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)

@pytest.mark.asyncio
async def test_schematic_analysis_pipeline_and_disclaimer():
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name
    try:
        create_mock_schematic_pdf(pdf_path)
        analysis = await schematic_analyzer.analyze(pdf_path, project_context="Fault_Analyser Industrial Monitor", max_pages=2)
        assert analysis.page_count == 2
        assert len(analysis.pages) == 2
        assert analysis.disclaimer == ENGINEERING_DISCLAIMER

        report = analysis.format_report()
        assert "Schematic Analysis Report" in report
        # Verify mandatory engineering disclaimer is strictly present
        assert "Visual interpretation — verify against source" in report
    finally:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)

@pytest.mark.asyncio
async def test_schematic_comparison_and_disclaimer():
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f1, tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f2:
        pdf1 = f1.name
        pdf2 = f2.name
    try:
        create_mock_schematic_pdf(pdf1, title="Rev A - Baseline")
        create_mock_schematic_pdf(pdf2, title="Rev B - Updated Decoupling")

        comp = await schematic_analyzer.compare_schematics(pdf1, pdf2, page_num=0)
        assert comp.pdf1 == os.path.basename(pdf1)
        assert comp.pdf2 == os.path.basename(pdf2)
        assert comp.disclaimer == ENGINEERING_DISCLAIMER

        comp_report = comp.format_report()
        assert "Schematic Revision Comparison" in comp_report
        assert "Visual interpretation — verify against source" in comp_report
    finally:
        for p in [pdf1, pdf2]:
            if os.path.exists(p):
                os.remove(p)
