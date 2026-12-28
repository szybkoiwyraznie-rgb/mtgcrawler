# Native xBRZ library provenance

`libsrwz_xbrz.dll` is a Windows x64 build of the repository-owned C ABI wrapper
and the unmodified vendored xBRZ sources in `tools/vendor/xbrz/`.

- xBRZ source: `atheros/xbrzscale`, commit
  `a2d8dce723e8fab548bf8460b46eeebfc64abca6`; see
  `tools/vendor/xbrz/PROVENANCE.md` and `License.txt`.
- Wrapper: `tools/xbrz_wrapper.cpp`; the C ABI export is explicit for Windows.
- Build tool: Zig 0.17.1, target `x86_64-windows-gnu`, C++17, shared library.
- Build command (from the project directory):
  `python -m ziglang c++ -target x86_64-windows-gnu -std=c++17 -O3 -DNDEBUG -shared -I tools tools/vendor/xbrz/xbrz.cpp tools/xbrz_wrapper.cpp -o kit/bin/libsrwz_xbrz.dll`
- SHA-256 at this checkpoint:
  `2d8cbcb6f16c0dc39b04872445ad3275b7d5923b8bab8dba02265d287733f4af`.
- The DLL imports Windows UCRT API-set libraries and `KERNEL32.dll`; it needs
  Windows 10/11 or a compatible UCRT installation. It does not need SDL,
  MinGW, or a C++ compiler at runtime.

The binary is a tool dependency, not game data. The Windows DLL has been
inspected for its PE header and exported `srwz_xbrz_scale_rgba` symbol; it has
not been executed on Windows in this Linux sandbox. The Linux `.so` build and
synthetic xBRZ golden tests remain the executable validation in this workspace.
