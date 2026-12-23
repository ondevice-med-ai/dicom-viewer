import inspect
from pathlib import Path

import dicom_viewer


def test_the_app_can_call_every_function():
    """Optional parameters may be added, but these calls must keep working."""
    path = Path("x")
    for name, args, options in (
        ("extract_zip", (path, path), {}), ("scan", (path,), {}), ("frame", (path, 0), {}), ("frame", (path,), {}),
        ("thumbnail", (path, 128), {}), ("thumbnail", (path,), {}), ("export", (path,), {}), ("viewer_assets", (), {}),
        ("export", (path, 0), {"center": 40.0, "width": 400.0, "bits": 8, "max_side": 1024, "crop": (0, 0, 2, 2)}),
    ):
        inspect.signature(getattr(dicom_viewer, name)).bind(*args, **options)


def test_errors_carry_a_reason():
    assert dicom_viewer.DicomError("damaged", "x").reason == "damaged"
