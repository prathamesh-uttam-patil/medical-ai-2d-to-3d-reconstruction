import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_FILES = sorted((ROOT / "src").rglob("*.py")) + sorted((ROOT / "application").glob("*.py"))


def test_python_source_files_parse():
    assert PYTHON_FILES, "No Python source files were found."
    for source_path in PYTHON_FILES:
        ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
