# Agent instructions

- Read [SPEC.md](SPEC.md) first. It fixes the goals and the connection with the app, not the internal design.
- The viewer must run in `example/` without changing the example. Read "Connection with the app" in `SPEC.md` before choosing a viewer library.
- Do not change the tests, `example/` or `SPEC.md` to make your work pass. Propose the change in an issue.
- Do not add features outside the goals.
- Never add DICOM files or real images. Tests create them in code.
- Run `uv run pytest` and report the full result, including failures.
