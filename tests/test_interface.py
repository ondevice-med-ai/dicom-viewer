import inspect

import dicom_viewer


def test_public_functions_keep_their_signature():
    expected = {"scan": ["folder"], "frame": ["path", "index"], "thumbnail": ["path", "size"],
                "export": ["path", "index", "center", "width", "bits", "max_side"]}
    for name, parameters in expected.items():
        assert list(inspect.signature(getattr(dicom_viewer, name)).parameters) == parameters


def test_errors_carry_a_reason():
    assert dicom_viewer.DicomError("damaged", "x").reason == "damaged"
