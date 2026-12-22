import hashlib

import numpy as np
import pydicom
import pytest

from dicom_viewer import scan

pytestmark = pytest.mark.reading


def test_groups_files_into_studies_and_series(make):
    make("a/1", SeriesInstanceUID="1.2.3.1")
    make("b/1", SeriesInstanceUID="1.2.3.2", Modality="MR")
    make("c/1", StudyInstanceUID="1.2.4", SeriesInstanceUID="1.2.4.1")
    studies = {study.uid: study for study in scan(make.folder).studies}
    assert set(studies) == {"1.2.3", "1.2.4"}
    assert {series.modality for series in studies["1.2.3"].series} == {"CT", "MR"}


def test_reports_what_the_application_needs(make):
    path = make("scan/IM1", StudyDate="20260314", StudyDescription="Chest CT", AccessionNumber="A-17",
                InstitutionName="Invented Clinic", PatientBirthDate="19800102", PatientSex="F")
    study, = scan(make.folder).studies
    assert (study.date, study.description, study.accession_number, study.institution) == (
        "2026-03-14", "Chest CT", "A-17", "Invented Clinic")
    assert study.patient == {"id": "TEST-1", "name": "Invented^Person", "birth_date": "19800102", "sex": "F"}
    instance = study.series[0].instances[0]
    assert instance.path == "scan/IM1" and instance.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert (instance.rows, instance.columns, instance.frames, instance.viewable) == (4, 6, 1, True)


def test_missing_tags_are_none(make):
    make("1", PatientName=None, PatientID=None, Modality=None)
    study, = scan(make.folder).studies
    assert study.date is None and study.patient["name"] is None and study.series[0].modality is None


def test_slices_follow_their_position(make):
    axial = [1, 0, 0, 0, 1, 0]
    for name, z, number in (("a", 10, 1), ("b", -5, 2), ("c", 2.5, 3)):
        make(name, ImagePositionPatient=[0, 0, z], ImageOrientationPatient=axial, InstanceNumber=number)
    paths = [instance.path for instance in scan(make.folder).studies[0].series[0].instances]
    assert paths == ["b", "c", "a"]


def test_without_every_position_the_number_decides(make):
    make("a", InstanceNumber=10)
    make("b", InstanceNumber=2, ImagePositionPatient=[0, 0, 5], ImageOrientationPatient=[1, 0, 0, 0, 1, 0])
    assert [i.path for i in scan(make.folder).studies[0].series[0].instances] == ["b", "a"]


def test_other_files_are_listed_with_a_reason(make):
    make("ok")
    (make.folder / "readme.txt").write_text("hello", encoding="utf-8")
    result = scan(make.folder)
    assert len(result.studies) == 1 and dict(result.skipped) == {"readme.txt": "not_dicom"}


def test_a_file_without_image_is_kept(make):
    make("report", PixelData=None, Rows=None, Columns=None)
    instance = scan(make.folder).studies[0].series[0].instances[0]
    assert (instance.viewable, instance.reason) == (False, "no_image")


def test_names_in_other_character_sets(make):
    make("1", SpecificCharacterSet="ISO_IR 192", PatientName="Ọláńrewájú^Adé")
    assert scan(make.folder).studies[0].patient["name"] == "Ọláńrewájú^Adé"


def test_never_decodes_pixels(make, monkeypatch):
    make("1", np.zeros((64, 64), "int16"))

    def refuse(self):
        raise AssertionError("scan must not decode pixels")

    monkeypatch.setattr(pydicom.dataset.Dataset, "pixel_array", property(refuse))
    assert scan(make.folder).studies


def test_source_files_are_not_changed(make):
    path = make("1")
    before = path.read_bytes(), path.stat().st_mtime_ns
    scan(make.folder)
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


def stack(make, heights, **tags):
    for number, z in enumerate(heights):
        make(f"slice{number}", ImagePositionPatient=[0, 0, z], ImageOrientationPatient=[1, 0, 0, 0, 1, 0],
             PixelSpacing=[1, 1], **tags)
    return scan(make.folder).studies[0].series[0]


def test_regular_slices_can_be_shown_in_3d(make):
    series = stack(make, [0, 2.5, 5, 7.5])
    assert series.volumetric is True
    assert series.instances[1].position == (0, 0, 2.5) and series.instances[1].orientation == (1, 0, 0, 0, 1, 0)


@pytest.mark.parametrize("heights", [[0], [0, 2.5, 5, 20], [0, 0, 2.5, 5]])
def test_missing_or_repeated_slices_stay_2d(make, heights):
    assert stack(make, heights).volumetric is False


def test_images_without_position_stay_2d(make):
    make("a")
    make("b")
    make("c")
    assert scan(make.folder).studies[0].series[0].volumetric is False
