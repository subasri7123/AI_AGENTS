# ==============================================================================
# Phase 12: Multimodal Image Processing & Hardware Vision Tests
# ==============================================================================
import io
import pytest
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

from core.processing.image_processor import (
    ImageProcessor,
    image_processor,
    ImageAnalysis,
    ENGINEERING_DISCLAIMER
)
from api.main import app

def generate_test_image(text: str = "IC_ESP32_S3_TEST", width: int = 400, height: int = 200) -> bytes:
    img = Image.new("RGB", (width, height), color="white")
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, width - 10, height - 10], outline="black", width=2)
    draw.text((30, 80), text, fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def test_image_validation_and_preprocessing():
    # 1. Valid image
    img_bytes = generate_test_image()
    valid, fmt, dims = image_processor.validate_image_bytes(img_bytes)
    assert valid is True
    assert fmt == "png"
    assert dims == (400, 200)

    # 2. Corrupt bytes
    corrupt_valid, err, _ = image_processor.validate_image_bytes(b"NOT_AN_IMAGE_BYTES_12345")
    assert corrupt_valid is False

    # 3. Oversized image downscaling
    large_img = generate_test_image(width=3000, height=2500)
    preprocessed = image_processor.preprocess_image(large_img)
    _, _, prep_dims = image_processor.validate_image_bytes(preprocessed)
    assert max(prep_dims) <= 2048

@pytest.mark.asyncio
async def test_image_ocr_and_disclaimer():
    img_bytes = generate_test_image(text="LM317_REGULATOR_IC")
    ocr_result = await image_processor.ocr(img_bytes)
    assert "LM317" in ocr_result or "REGULATOR" in ocr_result

@pytest.mark.asyncio
async def test_full_image_process_pipeline_and_disclaimer():
    img_bytes = generate_test_image(text="ESP32_WROOM_32_PCB")
    analysis = await image_processor.process(
        image_bytes=img_bytes,
        query="Inspect this MCU module for assembly orientation and pin 1 dot",
        filename="esp32_pcb_test.png"
    )
    assert analysis.size_bytes > 0
    assert analysis.disclaimer == ENGINEERING_DISCLAIMER

    report = analysis.format_report()
    assert "Visual Inspection & Hardware Analysis" in report
    # Mandatory Engineering Disclaimer
    assert "Visual interpretation — verify against source" in report

@pytest.mark.asyncio
async def test_image_comparison():
    img1 = generate_test_image(text="REV_A_GOLDEN_BOARD")
    img2 = generate_test_image(text="REV_B_MODIFIED_BOARD")

    comparison = await image_processor.compare_images(img1, img2, query="Compare Rev A and Rev B assemblies")
    assert comparison is not None
    assert "Visual interpretation — verify against source" in comparison

def test_api_image_analysis_endpoint():
    client = TestClient(app)
    img_bytes = generate_test_image(text="INA219_CURRENT_SENSOR")

    files = {"file": ("sensor.png", io.BytesIO(img_bytes), "image/png")}
    data = {"query": "Identify this current sensor module"}

    response = client.post("/api/image/analyze", files=files, data=data)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["status"] == "success"
    assert "report" in res_data
    assert "Visual interpretation — verify against source" in res_data["report"]
