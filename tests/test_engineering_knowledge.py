import pytest
from core.engineering_knowledge import DatasheetValidator, EngineeringKnowledgeVault

def test_pdf_validation_magic_bytes():
    # Valid PDF header
    valid_bytes = b"%PDF-1.4\nSome binary stream data here that simulates PDF content 1234567890" * 3
    ok, msg = DatasheetValidator.validate_pdf(valid_bytes)
    assert ok is True
    assert "Valid" in msg

    # Invalid header (HTML or plain text) > 100 bytes
    invalid_bytes = b"<html><head><title>Search Result</title></head><body>Error 404: Not a valid PDF file. Please check URL</body></html>"
    ok_inv, msg_inv = DatasheetValidator.validate_pdf(invalid_bytes)
    assert ok_inv is False
    assert "magic byte" in msg_inv

def test_sha256_computation():
    content = b"%PDF-1.4 sample data"
    sha = DatasheetValidator.compute_sha256(content)
    assert len(sha) == 64
    assert sha == DatasheetValidator.compute_sha256(content)

def test_secure_datasheet_vault_write(tmp_path):
    vault = EngineeringKnowledgeVault(tmp_path)
    valid_pdf = b"%PDF-1.5\n" + (b"0123456789" * 30)
    
    record = vault.secure_datasheet(
        project_name="Fault_Analyser",
        part_number="INA219",
        content=valid_pdf,
        source_url="https://ti.com/ina219.pdf"
    )
    assert record["part_number"] == "INA219"
    assert record["file_name"] == "INA219_datasheet.pdf"
    assert record["sha256"] is not None
