import pytest
from agents.work_agent import is_safe_external_url

def test_ssrf_protection_blocks_malicious_urls():
    assert is_safe_external_url("http://169.254.169.254/latest/meta-data/") is False
    assert is_safe_external_url("http://localhost:8000/api/settings") is False
    assert is_safe_external_url("http://127.0.0.1:8080/evil") is False
    assert is_safe_external_url("http://10.0.0.1/admin") is False
    assert is_safe_external_url("http://192.168.1.1/router") is False
    assert is_safe_external_url("ftp://example.com/file.pdf") is False

def test_ssrf_protection_allows_valid_public_urls():
    assert is_safe_external_url("https://www.ti.com/lit/ds/symlink/ina219.pdf") is True
    assert is_safe_external_url("https://www.espressif.com/documentation/esp32.pdf") is True
    assert is_safe_external_url("https://alldatasheet.com/search") is True
