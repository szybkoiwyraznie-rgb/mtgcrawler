# Offline Python wheels

These are unmodified CPython Windows x64 binary wheels downloaded from PyPI.
They are tool dependencies only; no game data is included.  The BAT installs
them with pip `--no-index`, so dependency installation does not use the network.

Supported interpreters: CPython 3.10, 3.11, 3.12, 3.13 and 3.14, Windows x64.
A 32-bit Python or another Python version needs compatible wheels supplied by
the user; the installer fails rather than silently downloading a different
binary.  Python itself (including `venv`/`pip` support) remains a prerequisite.

| Package | Versions included | PyPI project |
|---|---|---|
| NumPy | 2.2.6 (CPython 3.10–3.13), 2.3.4 (CPython 3.14) | https://pypi.org/project/numpy/ |
| Pillow | 11.3.0 (CPython 3.10–3.13), 12.0.0 (CPython 3.14) | https://pypi.org/project/Pillow/ |
| xxhash | 3.5.0 (CPython 3.10–3.13), 3.8.2 (CPython 3.14) | https://pypi.org/project/xxhash/ |

Each wheel filename identifies its exact ABI and platform.  `SHA256SUMS`
contains the SHA-256 of every wheel.  On 2026-12-28 all 15 hashes were also
compared with the SHA-256 digests in the corresponding PyPI JSON metadata;
there were no mismatches.  License texts extracted from the wheel dist-info
directories are in `licenses/`; the wheels also retain their own license files
when installed.

Download command used for each target (for example CPython 3.10; use the
corresponding ABI and the pinned package versions in the table):

```
python -m pip download --dest wheels --platform win_amd64 \
  --python-version 310 --implementation cp --abi cp310 --only-binary=:all: \
  --no-deps numpy==2.2.6 Pillow==11.3.0 xxhash==3.5.0
```

The actual downloads were pinned to the versions above.  No wheel was built
from game code or modified after download.
