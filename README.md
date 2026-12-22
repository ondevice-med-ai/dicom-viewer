# dicom-viewer

The package that opens medical images in the OnDevice Med AI app. It reads DICOM files on the user's own device and shows them as a doctor would view them, in 2D and, when the data allow it, in 3D. Nothing is uploaded.

The app installs this package directly. It is not a prototype or a benchmark: what is merged here is what patients will use.

It does **not** diagnose or segment. It is research software, not a medical device.

**Status:** the goals, the connection with the app and the first acceptance tests are defined. The implementation is open.

## Contribute

Read [SPEC.md](SPEC.md). It says **what** the package must do and how the app connects to it. **How** to build it, and in which order, is up to you. Before you start, open a short issue with your approach and the main libraries, so we can spot problems early.

```sh
uv sync
uv run pytest
```

The tests for reading, decoding and export fail until those parts exist. You can also help without writing code: try the viewer and tell us what a doctor needs.

**Never add real patient images, not even anonymised ones.** They can carry names in the file or in the picture, or make a person recognisable. Tests create their own images in code.

## Contact

Questions or ideas: [matteo.lai.97@gmail.com](mailto:matteo.lai.97@gmail.com). For errors and proposals, please open an issue, so that others can see it. **Never send patient data**, by email or in an issue.

---

Code is under [Apache-2.0](LICENSE).
