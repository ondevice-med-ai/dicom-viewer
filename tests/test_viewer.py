"""Only that the viewer can be installed. To check that it works, run the example app."""

import subprocess
import zipfile
from pathlib import Path

import pytest

from dicom_viewer import viewer_assets

pytestmark = pytest.mark.viewer
ROOT = Path(__file__).parent.parent


def test_the_app_finds_the_viewer():
    assert "DicomViewer" in (viewer_assets() / "viewer.js").read_text(encoding="utf-8")
    assert (viewer_assets() / "viewer.css").is_file()


def test_a_fresh_install_contains_the_viewer(tmp_path):
    """The app installs from a commit, without Node: every file must be committed and packaged."""
    listed = subprocess.run(["git", "ls-files", "src/dicom_viewer/viewer"], cwd=ROOT, capture_output=True, text=True,
                            check=True).stdout.split("\n")
    committed = {name.removeprefix("src/") for name in listed if name}
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(tmp_path)], cwd=ROOT, capture_output=True, check=True)
    wheel, = tmp_path.glob("*.whl")
    packaged = {name for name in zipfile.ZipFile(wheel).namelist() if name.startswith("dicom_viewer/viewer/")}
    assert "dicom_viewer/viewer/viewer.js" in committed and packaged == committed
