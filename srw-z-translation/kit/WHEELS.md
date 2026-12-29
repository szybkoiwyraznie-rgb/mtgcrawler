# Offline Python wheels

These are unmodified CPython Windows x64 binary wheels downloaded from PyPI.
They are tool dependencies only; no game data is included. The BAT installs
them with pip `--no-index`, so dependency installation does not use the network.

Supported interpreters: CPython 3.10, 3.11, 3.12, 3.13 and 3.14, Windows x64.
A 32-bit Python or another Python version needs compatible wheels supplied by
the user; the installer fails rather than silently downloading a different
binary. Python itself (including `venv`/`pip` support) remains a prerequisite.

| Package | Versions included | PyPI project |
|---|---|---|
| NumPy | 2.2.6 (CPython 3.10–3.13), 2.3.4 (CPython 3.14) | https://pypi.org/project/numpy/ |
| Pillow | 11.3.0 (CPython 3.10–3.13), 12.0.0 (CPython 3.14) | https://pypi.org/project/Pillow/ |
| xxhash | 3.5.0 (CPython 3.10–3.13), 3.8.2 (CPython 3.14) | https://pypi.org/project/xxhash/ |
| ONNX Runtime | 1.23.2 (CPython 3.10), 1.32.0 (CPython 3.11–3.14) | https://pypi.org/project/onnxruntime/ |
| flatbuffers | 26.12.11 (Python 3) | https://pypi.org/project/flatbuffers/ |
| packaging | 26.4 (Python 3) | https://pypi.org/project/packaging/ |
| protobuf | 7.37.1 (CPython 3.10 ABI3 Windows x64) | https://pypi.org/project/protobuf/ |
| coloredlogs / humanfriendly / pyreadline3 | 15.0.1 / 10.0 / 3.5.4 (CPython 3.10 dependency closure) | https://pypi.org/project/coloredlogs/ · https://pypi.org/project/humanfriendly/ · https://pypi.org/project/pyreadline3/ |
| sympy / mpmath | 1.14.0 / 1.3.0 (CPython 3.10 dependency closure) | https://pypi.org/project/sympy/ · https://pypi.org/project/mpmath/ |

Each wheel filename identifies its exact ABI and platform. `SHA256SUMS`
contains the SHA-256 of every one of the 28 bundled wheels. The original 15
NumPy/Pillow/xxhash hashes were previously compared with PyPI JSON metadata;
the additional ONNX Runtime dependency wheels were downloaded directly from
PyPI and their local hashes are recorded here. The CPython 3.10 closure also
includes `pyreadline3`, required by `humanfriendly` on Windows. License texts
extracted from wheel dist-info directories are in `licenses/` when available;
the wheels also retain their own license files when installed.

Download commands use the corresponding ABI and pinned versions, for example:

```
python -m pip download --dest wheels --platform win_amd64 \
  --python-version 310 --implementation cp --abi cp310 --only-binary=:all: \
  --no-deps numpy==2.2.6 Pillow==11.3.0 xxhash==3.5.0 onnxruntime==1.23.2
```

No wheel was built from game code or modified after download.
