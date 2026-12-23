import io
import json

import numpy as np
import pytest
from PIL import Image

from dicom_viewer import export

pytestmark = pytest.mark.export


def test_image_and_description_have_no_patient_data(make):
    path = make("1", np.full((50, 100), 40, "int16"), StudyDate="20260314", AccessionNumber="A-17",
                BodyPartExamined="CHEST", InstitutionName="Invented Clinic", WindowCenter=40, WindowWidth=400)
    data, description = export(path)
    assert Image.open(io.BytesIO(data)).size == (100, 50)
    assert (description["modality"], description["body_part"]) == ("CT", "CHEST")
    everything = data + json.dumps(description).encode()
    for private in (b"Invented", b"TEST-1", b"A-17", b"2026", b"1.2.3"):
        assert private not in everything


def test_large_images_are_reduced(make):
    data, _ = export(make("1", np.zeros((400, 200), "int16")), max_side=100)
    assert Image.open(io.BytesIO(data)).size == (50, 100)


def test_the_window_can_be_chosen(make):
    path = make("1", np.array([[0, 100], [200, 300]], "int16"))
    picture = np.asarray(Image.open(io.BytesIO(export(path, center=150, width=100)[0])).convert("L"))
    assert picture[0, 0] == 0 and picture[1, 1] == 255 and picture[0, 1] < picture[1, 0]


def test_what_is_lost_is_declared(make):
    pixels = np.array([[0, 100], [200, 1000]], "int32")
    description = export(make("1", pixels), center=150, width=200)[1]
    assert (description["stored_bits"], description["output_bits"]) == (32, 8)
    assert description["window"] == [50, 250] and description["clipped_share"] == 0.5
    assert description["scale"] == 1 and description["lossy_source"] is False


def test_without_a_window_nothing_is_clipped(make):
    data, description = export(make("1", np.array([[-5, 0], [10, 100_000]], "int32")))
    assert description["window"] == [-5, 100_000] and description["clipped_share"] == 0
    picture = np.asarray(Image.open(io.BytesIO(data)))
    assert picture.min() == 0 and picture.max() == 255


def test_16_bits_keep_differences_that_8_bits_lose(make):
    path = make("1", np.arange(4096, dtype="int16").reshape(64, 64))
    assert len(np.unique(np.asarray(Image.open(io.BytesIO(export(path, bits=16)[0]))))) == 4096
    assert len(np.unique(np.asarray(Image.open(io.BytesIO(export(path)[0]))))) == 256


@pytest.mark.parametrize("tag, expected", [("YES", "yes"), ("NO", "no"), (None, "unknown")])
def test_text_inside_the_picture_is_declared(make, tag, expected):
    tags = {} if tag is None else {"BurnedInAnnotation": tag}
    assert export(make("1", **tags))[1]["text_in_image"] == expected


def picture(path, **options):
    return np.asarray(Image.open(io.BytesIO(export(path, **options)[0])).convert("L"))


def test_the_window_is_in_real_values(make):
    path = make("1", np.array([[0, 100], [200, 300]], "int16"), RescaleSlope=2, RescaleIntercept=-1000)
    data, description = export(path, center=-700, width=600)
    assert description["window"] == [-1000, -400] and description["clipped_share"] == 0
    shades = np.asarray(Image.open(io.BytesIO(data)).convert("L"))
    assert shades[0, 0] == 0 and shades[1, 1] == 255


def test_monochrome1_is_shown_the_right_way_round(make):
    path = make("1", np.array([[0, 100], [200, 300]], "int16"), PhotometricInterpretation="MONOCHROME1")
    assert picture(path)[0, 0] == 255 and picture(path)[1, 1] == 0


def test_only_the_visible_area_is_exported(make):
    pixels = np.arange(40 * 60, dtype="int16").reshape(40, 60)
    path = make("1", pixels)
    whole, part = picture(path, center=1200, width=2400), picture(path, center=1200, width=2400, crop=(10, 5, 20, 8))
    assert part.shape == (8, 20) and (part == whole[5:13, 10:30]).all()


@pytest.mark.parametrize("orientation, plane", [
    ([1, 0, 0, 0, 1, 0], "axial"), ([1, 0, 0, 0, 0, -1], "coronal"), ([0, 1, 0, 0, 0, -1], "sagittal"),
    ([1, 0, 0, 0, 0.707107, 0.707107], "oblique"), (None, None),
])
def test_the_plane_is_described(make, orientation, plane):
    tags = {"ImageOrientationPatient": orientation} if orientation else {}
    assert export(make("1", **tags))[1]["plane"] == plane
