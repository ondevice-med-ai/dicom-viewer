# Example app

A tiny stand-in for the real app. It uses the package in the same way and with the same security rules.

```sh
uv run python example/host.py path/to/folder-or.zip
```

Then open the address it prints. Until the package is written, it stops with `NotImplementedError`.

It is ready when you can open a study, use the viewer, press **Send to model** and see the same image and area that you were looking at, and close it. The browser console must show no security errors.

Use only images that are public or created in code, and keep them outside this repository.
