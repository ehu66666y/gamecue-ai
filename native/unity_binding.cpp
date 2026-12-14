// GameCue AI · LSM. Windows x64 C ABI, no Unity or managed callbacks.
#include "runtime.hpp"
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <mutex>

#define EXPORT extern "C" __declspec(dllexport)

namespace {
// runtime.cpp owns one encoder and one decoder per module. An old client
// must never overwrite or cancel a newer client's models, even on reload.
std::mutex work;
std::mutex ownership;
uint64_t owner = 0;
uint64_t sequence = 0;

bool valid(const char* bytes, int size) {
    return size >= 0 && size <= 65536 && (!size || (bytes && !std::memchr(bytes, 0, size)));
}

// Convert the runtime's bounded, locale-free vectors to little-endian floats
// here. This avoids a managed string allocation per embedding dimension.
int numbers(const std::string& value, char* output, int capacity, bool ranking) {
    const auto left = value.find('[');
    const auto right = value.find(']');
    if (left == std::string::npos || right == std::string::npos || left >= right) return -3;
    const char* p = value.data() + left + 1;
    const char* end = value.data() + right;
    int bytes = 0;
    while (p < end) {
        float number;
        const auto parsed = std::from_chars(p, end, number);
        if (parsed.ec != std::errc() || !std::isfinite(number) || bytes + 4 > capacity) return -3;
        std::memcpy(output + bytes, &number, 4);
        bytes += 4;
        p = parsed.ptr;
        if (p != end && (*p++ != ',' || p == end)) return -3;
    }
    return (ranking ? bytes == 8 : bytes > 0 && bytes <= 8192) ? bytes : -3;
}
} // namespace

EXPORT int __cdecl gc_abi() noexcept { return 1; }

EXPORT uint64_t __cdecl gc_acquire() noexcept {
    try {
        std::lock_guard<std::mutex> lock(ownership);
        if (owner || sequence == UINT64_MAX) return 0;
        owner = ++sequence;
        return owner;
    } catch (...) { return 0; }
}

EXPORT void __cdecl gc_cancel(uint64_t lease) noexcept {
    try {
        std::lock_guard<std::mutex> lock(ownership);
        if (lease && lease == owner) gamecue::run({"cancel"});
    } catch (...) {}
}

EXPORT void __cdecl gc_release(uint64_t lease) noexcept {
    try {
        std::lock_guard<std::mutex> run(work);
        std::lock_guard<std::mutex> lock(ownership);
        if (!lease || lease != owner) return;
        gamecue::shutdown();
        owner = 0;
    } catch (...) {}
}

// No command strings, pointer ownership transfers or exceptions cross the ABI.
// Positive return = bytes written. Negative = invalid request, stale lease or
// inference failure. An empty generation remains a normal SDK fallback.
EXPORT int __cdecl gc_call(uint64_t lease, int op, const char* a, int n, const char* b, int m,
                           int param, char* output, int capacity) noexcept {
    try {
        if (!valid(a, n) || !valid(b, m) || !output || capacity < 1 || capacity > 65536) return -1;
        std::lock_guard<std::mutex> run(work);
        {
            std::lock_guard<std::mutex> lock(ownership);
            if (!lease || lease != owner) return -2;
        }
        const std::string first(a ? a : "", n), second(b ? b : "", m);
        std::string result;
        switch (op) {
            case 1:
            case 2:
                if (!n || param < 1 || param > 8) return -1;
                result = gamecue::run({op == 1 ? "open_intent" : "open_chat", first, std::to_string(param)});
                if (result != "ready") return -3;
                break;
            case 3:
                return numbers(gamecue::run({"embed", first}), output, capacity, false);
            case 4:
                if (param < 1 || param > 512) return -1;
                result = gamecue::run({"chat", first, second, std::to_string(param), "greedy"});
                break;
            case 5:
                if (param < 1 || param > 3000) return -1;
                return numbers(gamecue::run({"rank", first, second, "2", std::to_string(param)}),
                               output, capacity, true);
            default: return -1;
        }
        if (result.size() > static_cast<size_t>(capacity)) return -3;
        if (!result.empty()) std::memcpy(output, result.data(), result.size());
        return static_cast<int>(result.size());
    } catch (...) { return -3; }
}
