"""What the application calls. To be implemented; how is up to the implementation. See SPEC.md."""

from dataclasses import dataclass, field
from pathlib import Path


class DicomError(Exception):
    """A file that cannot be read or shown. ``reason`` is one of the codes listed in SPEC.md."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason


@dataclass(frozen=True)
class Instance:
    path: str                       # relative to the scanned folder, with "/"
    sha256: str
    sop_uid: str
    number: int | None
    frames: int
    rows: int | None
    columns: int | None
    viewable: bool
    reason: str | None = None       # why it cannot be shown
    position: tuple[float, float, float] | None = None  # millimetres, for 3D
    orientation: tuple[float, ...] | None = None        # six numbers, for 3D


@dataclass(frozen=True)
class Series:
    uid: str
    modality: str | None
    description: str | None
    body_part: str | None
    number: int | None
    instances: tuple[Instance, ...]  # in viewing order
    volumetric: bool = False         # the slices form a regular volume, so 3D is possible


@dataclass(frozen=True)
class Study:
    uid: str
    date: str | None                # YYYY-MM-DD
    description: str | None
    accession_number: str | None    # often printed on the report too
    institution: str | None
    patient: dict[str, str | None]  # id, name, birth_date, sex: exactly as written in the file
    series: tuple[Series, ...]


@dataclass(frozen=True)
class Frame:
    """One image with its stored values unchanged: same bit depth, no window applied, no rounding.

    ``pixels`` is row by row, little-endian. ``dtype`` is the NumPy type of the stored values, such as "<i2",
    "<u2", "<i4", "<f4" or "|u1".
    """

    rows: int
    columns: int
    kind: str                       # "gray" or "rgb"
    dtype: str
    pixels: bytes
    slope: float = 1.0              # real value = stored value * slope + intercept
    intercept: float = 0.0
    center: float | None = None     # suggested window, in real values
    width: float | None = None
    inverted: bool = False          # MONOCHROME1
    spacing_mm: tuple[float, float] | None = None  # row, column


@dataclass(frozen=True)
class Scan:
    studies: tuple[Study, ...]
    skipped: tuple[tuple[str, str], ...] = field(default=())  # path, reason


def scan(folder: Path) -> Scan:
    """List the studies in a folder by reading headers only, never pixels."""
    raise NotImplementedError


def extract_zip(archive: Path, destination: Path) -> None:
    """Extract into an empty folder that the app creates, scans and deletes.

    Raises DicomError("unsafe_archive") for a path outside the folder or a link, and DicomError("archive_too_large")
    beyond a documented limit on files and extracted bytes. The limit counts real bytes, not the declared ones.
    """
    raise NotImplementedError


def frame(path: Path, index: int = 0) -> Frame:
    """Decode one frame. Only this frame is held in memory.

    The size in the header is checked first: too large is "unsupported_image", even if the file is also cut.
    """
    raise NotImplementedError


def thumbnail(path: Path, size: int = 256) -> bytes:
    """A small PNG of the middle frame, without text or metadata."""
    raise NotImplementedError


def export(path: Path, index: int = 0, *, center: float | None = None, width: float | None = None,
           bits: int = 8, max_side: int | None = None,
           crop: tuple[int, int, int, int] | None = None) -> tuple[bytes, dict]:
    """A PNG for a multimodal model and a description of it, without patient data.

    ``center`` and ``width`` are in real values, after slope and intercept, as in Frame. MONOCHROME1 is shown the
    right way round. ``crop`` is x, y, width, height in original pixels, applied before ``max_side``.
    ``bits`` is 8 or 16, the highest the model accepts. The description states what was lost: see SPEC.md.
    """
    raise NotImplementedError


def viewer_assets() -> Path:
    """The folder with viewer.js, viewer.css and everything they need. The app serves it as it is."""
    return Path(__file__).parent / "viewer"
