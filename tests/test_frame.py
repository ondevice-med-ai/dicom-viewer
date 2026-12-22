import io

import numpy as np
import pytest
from PIL import Image

from dicom_viewer import DicomError, frame, thumbnail

pytestmark = pytest.mark.decoding


def gray(result):
    return np.frombuffer(result.pixels, result.dtype).reshape(result.rows, result.columns)


@pytest.mark.parametrize("rle", [False, True])
def test_grayscale_values_survive(make, rle):
    pixels = np.arange(-12, 12, dtype="int16").reshape(4, 6)
    result = frame(make("1", pixels, rle=rle, RescaleSlope=2, RescaleIntercept=-1000, WindowCenter=40, WindowWidth=400,
                        PixelSpacing=[0.5, 0.7]))
    assert result.kind == "gray" and (gray(result) == pixels).all()
    assert (result.slope, result.intercept, result.center, result.width) == (2, -1000, 40, 400)
    assert result.spacing_mm == (0.5, 0.7) and result.inverted is False


def test_colour(make):
    pixels = np.arange(4 * 6 * 3, dtype="uint8").reshape(4, 6, 3)
    result = frame(make("1", pixels))
    assert result.kind == "rgb" and result.pixels == pixels.tobytes()


@pytest.mark.parametrize("dtype, values", [
    ("uint8", (0, 255)), ("uint16", (0, 60000)), ("int16", (-32768, 32767)),
    ("int32", (-2_000_000_001, 2_000_000_001)), ("uint32", (0, 4_000_000_001)), ("float32", (-0.125, 1e-7)),
])
def test_every_bit_depth_is_kept_exactly(make, dtype, values):
    pixels = np.array([values, values[::-1]], dtype)
    result = frame(make("1", pixels))
    assert np.dtype(result.dtype) == pixels.dtype and (gray(result) == pixels).all()


def test_one_frame_of_many(make):
    pixels = np.stack([np.full((4, 6), value, "int16") for value in (1, 2, 3)])
    path = make("1", pixels)
    assert (gray(frame(path, 2)) == 3).all()
    with pytest.raises(IndexError):
        frame(path, 3)


def test_monochrome1_is_marked(make):
    assert frame(make("1", PhotometricInterpretation="MONOCHROME1")).inverted is True


def test_several_windows_use_the_first(make):
    result = frame(make("1", WindowCenter=[40, 300], WindowWidth=[400, 1500]))
    assert (result.center, result.width) == (40, 400)


def test_problems_have_a_reason(make):
    text = make.folder / "note.txt"
    text.write_text("hello", encoding="utf-8")
    cut = make("cut", np.ones((64, 64), "int16"))
    cut.write_bytes(cut.read_bytes()[:-2000])
    huge = make("huge", Rows=20000, Columns=20000)
    for path, reason in ((text, "not_dicom"), (cut, "damaged"), (huge, "unsupported_image"),
                         (make("empty", PixelData=None), "no_image")):
        with pytest.raises(DicomError) as error:
            frame(path)
        assert error.value.reason == reason, path.name


def test_errors_do_not_name_the_patient(make):
    path = make("cut", np.ones((64, 64), "int16"))
    path.write_bytes(path.read_bytes()[:-2000])
    with pytest.raises(DicomError) as error:
        frame(path)
    assert "Invented" not in str(error.value) and "TEST-1" not in str(error.value)


def test_thumbnail_is_a_small_clean_png(make):
    data = thumbnail(make("1", np.arange(600 * 300, dtype="int32").reshape(600, 300).astype("int16")), 128)
    picture = Image.open(io.BytesIO(data))
    assert picture.format == "PNG" and picture.size == (64, 128) and not picture.info
    assert b"Invented" not in data
