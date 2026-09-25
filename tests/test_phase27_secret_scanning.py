"""
Test Phase 27: Automated Secret Scanning & Zero Leak Guarantee.
Validates that the entire repository contains 0 unredacted secrets, credentials, or private keys.
"""

from pathlib import Path
from scripts.scan_secrets import run_scanner, scan_file


def test_repo_has_zero_secret_leaks():
    repo_root = Path(__file__).resolve().parent.parent
    exit_code = run_scanner(repo_root)
    assert exit_code == 0, "Secret scanner identified sensitive credentials or unredacted keys in repository!"


def test_scanner_detects_prohibited_patterns(tmp_path):
    # Test AWS Key detection (split to avoid matching static scanner on test file itself)
    test_aws = tmp_path / "leak_aws.txt"
    test_aws.write_text("aws_key = " + "AK" + "IAIOSFODNN7EXAMPLE")
    issues = scan_file(test_aws)
    assert any("AWS Access Key" in desc for _, desc in issues)

    # Test Banned Password detection
    test_pw = tmp_path / "leak_pw.txt"
    test_pw.write_text("password = " + "Astra" + "Omni" + "@2026")
    issues_pw = scan_file(test_pw)
    assert any("Forbidden leaked literal" in desc for _, desc in issues_pw)

    # Test Redacted Token is permitted
    test_clean = tmp_path / "clean.txt"
    test_clean.write_text("ADMIN_PASSWORD = [REDACTED]\nSECRET_KEY = [REDACTED]\n")
    issues_clean = scan_file(test_clean)
    assert len(issues_clean) == 0
