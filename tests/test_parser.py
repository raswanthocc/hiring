import sys
import os
import tempfile
from pathlib import Path
sys.path.insert(0, str(__file__).rsplit("/tests", 1)[0])

from parse_emails import sanitize_name, save_email_body, save_attachment

def test_sanitize_name_basic():
    assert sanitize_name("John Doe") == "John Doe"

def test_sanitize_name_strips_special_chars():
    result = sanitize_name("John/Doe:Test*")
    assert "/" not in result
    assert ":" not in result
    assert "*" not in result

def test_sanitize_name_email_fallback():
    result = sanitize_name("john.doe@gmail.com")
    assert result == "john.doe@gmail.com"

def test_save_email_body_creates_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        folder = Path(tmpdir) / "CandidateName"
        folder.mkdir()
        save_email_body(folder, "Hello, I am applying.")
        assert (folder / "email_body.txt").exists()
        assert (folder / "email_body.txt").read_text() == "Hello, I am applying."

def test_save_email_body_does_not_overwrite():
    with tempfile.TemporaryDirectory() as tmpdir:
        folder = Path(tmpdir) / "CandidateName"
        folder.mkdir()
        save_email_body(folder, "First content")
        save_email_body(folder, "Second content")
        assert (folder / "email_body.txt").read_text() == "First content"

def test_save_attachment_writes_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        folder = Path(tmpdir) / "CandidateName"
        folder.mkdir()
        save_attachment(folder, "resume.pdf", b"%PDF-content")
        assert (folder / "resume.pdf").exists()
        assert (folder / "resume.pdf").read_bytes() == b"%PDF-content"
