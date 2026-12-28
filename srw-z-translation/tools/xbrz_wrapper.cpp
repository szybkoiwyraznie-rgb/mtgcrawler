// Minimal C ABI for the vendored xBRZ implementation; no SDL dependency.
// xBRZ itself is GPL-3.0-or-later; see vendor/xbrz/License.txt.
#include <cstdint>
#include <vector>
#include "vendor/xbrz/xbrz.h"

#if defined(_WIN32)
#define SRWZ_XBRZ_EXPORT __declspec(dllexport)
#else
#define SRWZ_XBRZ_EXPORT __attribute__((visibility("default")))
#endif

extern "C" SRWZ_XBRZ_EXPORT int srwz_xbrz_scale_rgba(const unsigned char* src,
                                                     unsigned char* dst,
                                                     int width, int height, int factor) {
    if (src == nullptr || dst == nullptr || width <= 0 || height <= 0 ||
        factor < 2 || factor > xbrz::SCALE_FACTOR_MAX) {
        return -1;
    }
    const std::size_t source_pixels = static_cast<std::size_t>(width) *
                                      static_cast<std::size_t>(height);
    const std::size_t target_pixels = source_pixels *
                                      static_cast<std::size_t>(factor) *
                                      static_cast<std::size_t>(factor);
    try {
        std::vector<std::uint32_t> source(source_pixels);
        std::vector<std::uint32_t> target(target_pixels);
        for (std::size_t i = 0; i < source_pixels; ++i) {
            const unsigned char* p = src + i * 4;
            // xBRZ ARGB is A:R:G:B in a uint32_t, independently of host bytes.
            source[i] = (static_cast<std::uint32_t>(p[3]) << 24) |
                        (static_cast<std::uint32_t>(p[0]) << 16) |
                        (static_cast<std::uint32_t>(p[1]) << 8) |
                        static_cast<std::uint32_t>(p[2]);
        }
        xbrz::scale(static_cast<std::size_t>(factor), source.data(), target.data(),
                    width, height, xbrz::ColorFormat::ARGB);
        for (std::size_t i = 0; i < target_pixels; ++i) {
            const std::uint32_t p = target[i];
            unsigned char* out = dst + i * 4;
            out[0] = static_cast<unsigned char>((p >> 16) & 0xff); // R
            out[1] = static_cast<unsigned char>((p >> 8) & 0xff);  // G
            out[2] = static_cast<unsigned char>(p & 0xff);         // B
            out[3] = static_cast<unsigned char>((p >> 24) & 0xff); // A
        }
    } catch (...) {
        return -2;
    }
    return 0;
}
