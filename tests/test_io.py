import zipfile

import pytest

from medical_ai.io import safe_extract_zip


def test_safe_extract_zip_extracts_valid_archive(tmp_path):
    archive = tmp_path / "valid.zip"
    destination = tmp_path / "output"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("series/slice_001.txt", "synthetic slice placeholder")

    extracted = safe_extract_zip(archive, destination)

    assert len(extracted) == 1
    assert (destination / "series" / "slice_001.txt").read_text() == "synthetic slice placeholder"


@pytest.mark.parametrize("member_name", ["../escape.txt", "/absolute.txt", "folder/../../escape.txt", r"..\escape.txt"])
def test_safe_extract_zip_rejects_traversal(tmp_path, member_name):
    archive = tmp_path / "unsafe.zip"
    destination = tmp_path / "output"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(member_name, "must not be extracted")

    with pytest.raises(ValueError, match="Unsafe ZIP path"):
        safe_extract_zip(archive, destination)

    assert not (tmp_path / "escape.txt").exists()


def test_safe_extract_zip_rejects_corrupt_archive(tmp_path):
    archive = tmp_path / "corrupt.zip"
    archive.write_bytes(b"not a zip")
    with pytest.raises(zipfile.BadZipFile):
        safe_extract_zip(archive, tmp_path / "output")
