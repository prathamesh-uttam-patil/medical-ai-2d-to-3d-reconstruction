"""Safe input archive utilities."""
from __future__ import annotations

import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath


def safe_extract_zip(zip_path: str | Path, destination: str | Path) -> list[Path]:
    """Validate and extract a ZIP archive without permitting path traversal.

    Returns the extracted file paths. Symlink entries and absolute/parent-traversal
    paths are rejected. This utility does not impose an archive-size limit.
    """
    archive_path = Path(zip_path)
    target_root = Path(destination).resolve()
    target_root.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []

    with zipfile.ZipFile(archive_path, "r") as archive:
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise ValueError(f"ZIP integrity check failed at: {corrupt_member}")

        planned: list[tuple[zipfile.ZipInfo, Path]] = []
        for info in archive.infolist():
            normalized_name = info.filename.replace("\\", "/")
            pure_name = PurePosixPath(normalized_name)

            if (
                not normalized_name
                or pure_name.is_absolute()
                or (pure_name.parts and ":" in pure_name.parts[0])
                or any(part in {"..", "."} for part in pure_name.parts)
            ):
                raise ValueError(f"Unsafe ZIP path detected: {info.filename}")

            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                raise ValueError(f"ZIP symlink entries are not supported: {info.filename}")

            output_path = (target_root / Path(*pure_name.parts)).resolve()
            try:
                output_path.relative_to(target_root)
            except ValueError as exc:
                raise ValueError(f"Unsafe ZIP path detected: {info.filename}") from exc
            planned.append((info, output_path))

        for info, output_path in planned:
            if info.is_dir():
                output_path.mkdir(parents=True, exist_ok=True)
                continue

            output_path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info, "r") as source, output_path.open("wb") as sink:
                shutil.copyfileobj(source, sink)
            extracted.append(output_path)

    return extracted
