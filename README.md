# dicom-viewer

**Status: not usable yet.** The goals, the connection with the app and the first acceptance tests are defined. The implementation is open.

This package will open medical images in the [OnDevice Med AI](https://github.com/ondevice-med-ai) app. It will read DICOM files on the user's own device and show them as a doctor would view them, in 2D and, when the data allow it, in 3D. Nothing will be uploaded.

It is not a prototype or a benchmark: the app will install this package. It will use only a numbered release that the maintainer has approved, so a merge does not reach patients by itself.

It will **not** diagnose or segment. It is research software, not a medical device.

## Contribute

Read [SPEC.md](SPEC.md). It says **what** the package must do and how the app connects to it. Only that connection is fixed: **how** to build the rest, and in which order, is up to you. Fork the repository and open a pull request. Open it early, as a draft, and name the main libraries: that way we can spot a problem, such as a viewer library that the app would block, before you have done much work.

```sh
uv sync
uv run pytest
```

To see your work as the app will use it, run the [example app](example/) on a folder of DICOM files:

```sh
uv run python example/host.py path/to/folder
```

The tests for reading, decoding, export and the viewer fail until those parts exist, so the automatic check skips them. When you implement a part, remove its marker from the last line of [`tests.yml`](.github/workflows/tests.yml) in the same pull request. For the viewer, the tests only check that its files are ready to install. The real check is the example app.

**Doctors can help without writing code.** Read the [goals](SPEC.md#goals) and open an issue: what is missing, what is wrong, and what would make you distrust an image?

**Never add real patient images, not even anonymised ones.** They can carry names in the file or in the picture, or make a person recognisable. Tests create their own images in code.

## Contact

Questions or ideas: [matteo.lai.97@gmail.com](mailto:matteo.lai.97@gmail.com). For errors and proposals, please open an issue, so that others can see it. **Never send patient data**, by email or in an issue.

---

Code is under [Apache-2.0](LICENSE).
