# ==============================================================================
# Phase 8: Engineering Knowledge Vault & RAG Tests
# ==============================================================================
import os
import pytest
import tempfile
from fastapi.testclient import TestClient
from core.db.engine import init_pg_tables
from core.knowledge.chunker import DocumentChunker, document_chunker
from core.knowledge.extractor import DocumentExtractor, document_extractor
from core.knowledge.vault import KnowledgeVault, knowledge_vault
from api.main import app

SAMPLE_DATASHEET_TEXT = """# IIS3DWB Ultra-wide Bandwidth Vibration Sensor
The IIS3DWB is a system-in-package featuring a 3-axis digital vibration sensor with a low noise and ultra-wide, flat frequency response range from DC up to 6 kHz (±3 dB).
The wide bandwidth, low noise down to 75 ug/sqrt(Hz) in 3-axis mode, and high mechanical shock survivability make the IIS3DWB ideal for industrial condition monitoring and predictive maintenance.

# Pin Configuration and SPI Interface
The IIS3DWB supports both SPI (4-wire and 3-wire) and I2C serial digital interfaces.
The SPI clock frequency can operate at up to 10 MHz.
The device operates from a 2.1 V to 3.6 V analog power supply (VDD) and 1.62 V to 3.6 V digital interface supply (VDD_IO).
Recommended decoupling: 100 nF ceramic capacitor placed as close as possible to the VDD pin, in parallel with a 10 uF bulk capacitor.

# Operating Modes and Registers
The CTRL1_XL register (address 0x10) configures accelerometer output data rate (ODR) up to 26.7 kHz in high-performance mode.
Embedded 3 kB FIFO allows data buffering up to 512 slots of 16-bit 3-axis acceleration samples.
"""

@pytest.mark.asyncio
async def test_chunker_overlap_and_bounds():
    chunker = DocumentChunker(chunk_size=150, overlap=30)
    text = (
        "The IIS3DWB is an ultra-wide bandwidth 3-axis vibration sensor. "
        "It features high shock resistance up to 10000g. "
        "It supports SPI up to 10 MHz. "
        "Designed specifically for predictive maintenance in harsh environments."
    )
    chunks = chunker.chunk_text(text, page_number=2, section="Features")
    assert len(chunks) >= 2
    assert chunks[0]["page_number"] == 2
    assert chunks[0]["section"] == "Features"
    assert chunks[0]["content"] != ""
    # Verify overlap exists between consecutive chunks
    assert any(word in chunks[1]["content"] for word in chunks[0]["content"].split()[-3:])

def test_document_extractor_text():
    with tempfile.NamedTemporaryFile("w+", suffix=".txt", delete=False) as f:
        f.write(SAMPLE_DATASHEET_TEXT)
        f_path = f.name

    try:
        data = document_extractor.extract(f_path)
        assert data["page_count"] >= 2
        assert len(data["pages"]) >= 2
        assert len(data["file_hash"]) == 64
        assert "IIS3DWB" in data["pages"][0]["text"]
    finally:
        if os.path.exists(f_path):
            os.remove(f_path)

@pytest.mark.asyncio
async def test_knowledge_vault_ingestion_and_search():
    await init_pg_tables()

    with tempfile.NamedTemporaryFile("w+", suffix=".md", delete=False) as f:
        f.write(SAMPLE_DATASHEET_TEXT)
        f_path = f.name

    try:
        # 1. Ingest document
        ingest_res = await knowledge_vault.ingest_document(
            file_path=f_path,
            metadata={
                "component": "IIS3DWB",
                "manufacturer": "STMicroelectronics",
                "project_name": "Fault_Analyser",
                "revision": "v2.1"
            }
        )
        assert ingest_res["id"] > 0
        assert ingest_res["chunk_count"] >= 3
        doc_id = ingest_res["id"]

        # 2. Search query (bandwidth)
        results = await knowledge_vault.search("What is the frequency bandwidth of IIS3DWB?", project_name="Fault_Analyser")
        assert len(results) > 0
        top = results[0]
        assert "IIS3DWB" in top["component"] or "IIS3DWB" in top["content"]
        assert any("6 kHz" in r["content"] or "vibration" in r["content"].lower() for r in results)

        # 3. Provenance synthesis
        qa_res = await knowledge_vault.get_answer_with_provenance("What is the maximum SPI clock speed?", project_name="Fault_Analyser")
        assert qa_res["answer"] is not None
        assert len(qa_res["sources"]) > 0
        source = qa_res["sources"][0]
        assert "document" in source
        assert "page" in source
        assert "snippet" in source

        # 4. List documents
        doc_list = await knowledge_vault.list_documents(project_name="Fault_Analyser")
        assert any(d["id"] == doc_id for d in doc_list)

        # 5. Delete document
        deleted = await knowledge_vault.delete_document(doc_id)
        assert deleted is True

        # Verify deletion
        after_delete = await knowledge_vault.list_documents(project_name="Fault_Analyser")
        assert not any(d["id"] == doc_id for d in after_delete)

    finally:
        if os.path.exists(f_path):
            os.remove(f_path)

def test_api_knowledge_routes():
    client = TestClient(app)

    # 1. List documents
    r_list = client.get("/api/knowledge")
    assert r_list.status_code == 200
    assert "documents" in r_list.json()

    # 2. Search endpoint
    r_search = client.get("/api/knowledge/search?q=vibration")
    assert r_search.status_code == 200
    assert "results" in r_search.json()

    # 3. Ask endpoint
    r_ask = client.post("/api/knowledge/ask", json={"query": "What decoupling capacitors are needed?"})
    assert r_ask.status_code == 200
    assert "data" in r_ask.json()
