import stat
import zipfile

import pytest

from dicom_viewer import DicomError, extract_zip, scan

pytestmark = pytest.mark.reading


def pack(path, *entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries:
            archive.writestr(name, data)
    return path


@pytest.fixture
def destination(tmp_path):
    folder = tmp_path / "out"
    folder.mkdir()
    return folder


def test_a_zip_is_extracted_and_scanned(make, tmp_path, destination):
    data = make("1").read_bytes()
    extract_zip(pack(tmp_path / "a.zip", ("CD/IM1", data)), destination)
    assert scan(destination).studies[0].series[0].instances[0].path == "CD/IM1"


@pytest.mark.parametrize("name", ["../outside", "a/../../outside", "/outside", "C:/outside", "..\\outside"])
def test_nothing_is_written_outside(tmp_path, destination, name):
    before = set(tmp_path.rglob("*"))
    archive = pack(tmp_path / "a.zip", (name, b"x"))
    with pytest.raises(DicomError) as error:
        extract_zip(archive, destination)
    assert error.value.reason == "unsafe_archive"
    assert {path for path in tmp_path.rglob("*") if destination not in path.parents} == before | {archive}


def test_links_are_refused(tmp_path, destination):
    link = zipfile.ZipInfo("link")
    link.create_system, link.external_attr = 3, (stat.S_IFLNK | 0o777) << 16
    with pytest.raises(DicomError) as error:
        extract_zip(pack(tmp_path / "a.zip", (link, "/etc")), destination)
    assert error.value.reason == "unsafe_archive"


def test_too_many_files_are_refused(tmp_path, destination):
    archive = pack(tmp_path / "a.zip", *((f"{number}", b"") for number in range(100_001)))
    with pytest.raises(DicomError) as error:
        extract_zip(archive, destination)
    assert error.value.reason == "archive_too_large"


def test_not_a_zip(tmp_path, destination):
    path = tmp_path / "a.zip"
    path.write_bytes(b"hello")
    with pytest.raises(DicomError) as error:
        extract_zip(path, destination)
    assert error.value.reason == "damaged"
