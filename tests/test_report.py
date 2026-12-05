"""Do the README and memo say what the code produces?"""
import json
import shutil
import subprocess

import pytest

from conftest import ROOT
from main import compute
from src import report


def test_documents_match_a_fresh_run(curve):
    numbers, _, _, robustness = compute(curve)
    report.check_claims(numbers)
    for name, text in report.documents(ROOT, numbers, robustness).items():
        assert (ROOT / name).read_text() == text, f"{name} is out of date: run python main.py"
    stored = json.loads((ROOT / "outputs" / "numbers.json").read_text())
    assert stored.keys() == numbers.keys()
    for key, value in numbers.items():
        if isinstance(value, str):
            assert stored[key] == value, key
        else:
            assert abs(stored[key] - value) <= 1e-9 * max(1, abs(value)), key


def test_pdf_is_not_stale(tmp_path):
    """memo.pdf must contain exactly what memo.tex produces now."""
    if not (shutil.which("pdftotext") and shutil.which("pdflatex")):
        pytest.skip("pdftotext or pdflatex not installed")
    shutil.copy(ROOT / "memo.tex", tmp_path / "memo.tex")
    shutil.copytree(ROOT / "outputs" / "figures", tmp_path / "outputs" / "figures")
    assert report.build_pdf(tmp_path)

    def text(path):
        return subprocess.run(["pdftotext", "-layout", str(path), "-"],
                              check=True, capture_output=True, text=True).stdout

    assert text(ROOT / "memo.pdf") == text(tmp_path / "memo.pdf")
