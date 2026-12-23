"""No medical image may be added to this repository, not even an anonymised one."""

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
# DICOM, other medical formats, and archives that could contain them.
FORBIDDEN = (
    ".dcm", ".dicom", ".ima", ".nii", ".nii.gz", ".nrrd", ".nhdr", ".mha", ".mhd",
    ".zip", ".7z", ".rar", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".iso",
)  # fmt: skip


def problem(name: str, start: bytes) -> str | None:
    """Return why a file is not allowed, or None. `start` is its first 132 bytes."""
    base = name.rsplit("/", 1)[-1].lower()
    if base == "dicomdir" or base.endswith(FORBIDDEN):
        return "forbidden file type"
    if start[128:132] == b"DICM":
        return "DICOM content"
    # Old DICOM files have no preamble: they start with a low tag of group 0002 or 0008.
    if start[:2] in (b"\x02\x00", b"\x08\x00") and start[3:4] == b"\x00":
        return "DICOM content without preamble"
    return None


def test_repository_has_no_medical_images():
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    found = {}
    for name in filter(None, listed.stdout.decode("utf-8").split("\0")):
        path = ROOT / name
        if path.is_file():
            with path.open("rb") as file:
                if reason := problem(name, file.read(132)):
                    found[name] = reason
    assert not found, f"Remove these files and tell the maintainer: {found}"


@pytest.mark.parametrize(
    ("name", "start"),
    [
        ("scan.DCM", b""),
        ("a/DICOMDIR", b""),
        ("brain.nii.gz", b""),
        ("study.zip", b""),
        ("notes.txt", bytes(128) + b"DICM"),
        ("IM0001", b"\x08\x00\x05\x00CS"),
    ],
)
def test_medical_images_are_found(name, start):
    assert problem(name, start)


def test_ordinary_files_are_allowed():
    assert problem("README.md", b"# dicom-viewer") is None
    assert problem("docs/screen.png", b"\x89PNG\r\n\x1a\n") is None
