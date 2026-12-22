"""Synthetic DICOM files, created in code. No real image is ever used."""

import numpy as np
import pytest
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian, RLELossless, generate_uid


@pytest.fixture
def make(tmp_path):
    folder = tmp_path / "disc"
    folder.mkdir()

    def write(name, pixels=None, *, rle=False, **tags):
        """Write one file and return its path. ``pixels``: 2D, 3D for frames, (rows, columns, 3) uint8 for colour."""
        pixels = np.zeros((4, 6), "int16") if pixels is None else pixels
        colour = pixels.dtype == np.uint8 and pixels.shape[-1] == 3
        ds = Dataset()
        ds.file_meta = FileMetaDataset()
        ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
        ds.SOPClassUID = ds.file_meta.MediaStorageSOPClassUID = CTImageStorage
        ds.SOPInstanceUID = ds.file_meta.MediaStorageSOPInstanceUID = generate_uid()
        ds.StudyInstanceUID, ds.SeriesInstanceUID, ds.Modality = "1.2.3", "1.2.3.1", "CT"
        ds.PatientName, ds.PatientID = "Invented^Person", "TEST-1"
        frames = pixels.shape[0] if pixels.ndim == 3 and not colour else 1
        if frames > 1:
            ds.NumberOfFrames = frames
        ds.Rows, ds.Columns = pixels.shape[:2] if colour or pixels.ndim == 2 else pixels.shape[1:]
        ds.SamplesPerPixel = 3 if colour else 1
        ds.PhotometricInterpretation = "RGB" if colour else "MONOCHROME2"
        if colour:
            ds.PlanarConfiguration = 0
        ds.BitsAllocated = ds.BitsStored = pixels.dtype.itemsize * 8
        ds.HighBit = ds.BitsStored - 1
        ds.PixelRepresentation = int(pixels.dtype.kind == "i")
        if pixels.dtype.kind == "f":
            del ds.BitsStored, ds.HighBit, ds.PixelRepresentation
            ds.FloatPixelData = pixels.astype("<f4").tobytes()
        else:
            ds.PixelData = pixels.tobytes()
        for key, value in tags.items():
            if value is None:
                delattr(ds, key)
            else:
                setattr(ds, key, value)
        if rle:
            ds.compress(RLELossless)
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        ds.save_as(path, enforce_file_format=True)
        return path

    write.folder = folder
    return write
