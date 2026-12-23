#include "arisa_audio.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <mutex>
#include <vector>

namespace {
struct AudioEngine {
    explicit AudioEngine(uint32_t capacity, bool filter)
        : ring(capacity), filter_enabled(filter) {}

    std::vector<int16_t> ring;
    std::mutex mutex;
    size_t head = 0, count = 0;
    bool filter_enabled;
    double previous_input = 0, previous_output = 0;
    arisa_audio_stats stats{};
};

int32_t decode_sample(const uint8_t* bytes) {
    const int32_t value = static_cast<int32_t>(bytes[0]) | (static_cast<int32_t>(bytes[1]) << 8);
    return value >= 32768 ? value - 65536 : value;
}
}

uint32_t arisa_native_abi_version(void) { return 1; }

void* arisa_audio_create(uint32_t capacity_samples, int32_t filter_enabled) {
    if (!capacity_samples || capacity_samples > 16000000) return nullptr;
    try { return new AudioEngine(capacity_samples, filter_enabled != 0); }
    catch (...) { return nullptr; }
}

void arisa_audio_destroy(void* handle) {
    delete static_cast<AudioEngine*>(handle);
}

int32_t arisa_audio_write(void* handle, const uint8_t* pcm, uint32_t bytes) {
    if (!handle || (!pcm && bytes) || bytes % 2) return -1;
    try {
        auto& engine = *static_cast<AudioEngine*>(handle);
        std::lock_guard<std::mutex> guard(engine.mutex);
        const size_t samples = bytes / 2;
        if (samples > engine.ring.size() - engine.count) return -2;
        double energy = 0;
        int32_t peak = 0;
        for (size_t i = 0; i < samples; ++i) {
            const int32_t input = decode_sample(pcm + i * 2);
            peak = std::max(peak, std::abs(input));
            energy += static_cast<double>(input) * input;
            double output = input;
            if (engine.filter_enabled) {
                // A gentle DC blocker and soft attenuation below 100 PCM units.
                output = input - engine.previous_input + 0.995 * engine.previous_output;
                engine.previous_input = input;
                engine.previous_output = output;
                const double magnitude = std::abs(output);
                if (magnitude < 100) output *= 0.15 + 0.85 * magnitude / 100;
            }
            const auto sample = static_cast<int16_t>(std::clamp(std::lround(output), -32768L, 32767L));
            engine.ring[(engine.head + engine.count + i) % engine.ring.size()] = sample;
        }
        engine.count += samples;
        engine.stats.total_samples += samples;
        engine.stats.last_rms = samples ? std::sqrt(energy / samples) : 0;
        engine.stats.last_peak = peak;
        return 0;
    } catch (...) { return -3; }
}

int32_t arisa_audio_read(void* handle, uint8_t* output, uint32_t capacity_bytes) {
    if (!handle || (!output && capacity_bytes) || capacity_bytes % 2) return -1;
    try {
        auto& engine = *static_cast<AudioEngine*>(handle);
        std::lock_guard<std::mutex> guard(engine.mutex);
        const size_t count = std::min(engine.count, static_cast<size_t>(capacity_bytes / 2));
        for (size_t i = 0; i < count; ++i) {
            const auto sample = static_cast<uint16_t>(engine.ring[engine.head]);
            output[i * 2] = static_cast<uint8_t>(sample & 255);
            output[i * 2 + 1] = static_cast<uint8_t>(sample >> 8);
            engine.head = (engine.head + 1) % engine.ring.size();
        }
        engine.count -= count;
        return static_cast<int32_t>(count * 2);
    } catch (...) { return -3; }
}

int32_t arisa_audio_get_stats(void* handle, arisa_audio_stats* stats) {
    if (!handle || !stats) return -1;
    try {
        auto& engine = *static_cast<AudioEngine*>(handle);
        std::lock_guard<std::mutex> guard(engine.mutex);
        *stats = engine.stats;
        stats->queued_samples = static_cast<uint32_t>(engine.count);
        return 0;
    } catch (...) { return -3; }
}
