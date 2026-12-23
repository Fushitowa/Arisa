#include "arisa_audio.h"
#include <atomic>
#include <cmath>
#include <cstdio>
#include <memory>
#include <thread>

#define CHECK(condition) do { if (!(condition)) { std::fprintf(stderr, "Failed at line %d: %s\n", __LINE__, #condition); return 1; } } while (false)

int main() {
    CHECK(arisa_native_abi_version() == 1);
    CHECK(!arisa_audio_create(0, 0));
    std::unique_ptr<void, decltype(&arisa_audio_destroy)> engine(arisa_audio_create(3, 0), arisa_audio_destroy);
    CHECK(engine);
    const uint8_t input[] = {0, 128, 0, 0, 255, 127};
    uint8_t output[6]{};
    CHECK(arisa_audio_write(engine.get(), input, 3) == -1);
    CHECK(arisa_audio_write(engine.get(), input, 6) == 0);
    CHECK(arisa_audio_write(engine.get(), input, 2) == -2);
    arisa_audio_stats stats{};
    CHECK(arisa_audio_get_stats(engine.get(), &stats) == 0);
    CHECK(stats.total_samples == 3 && stats.queued_samples == 3 && stats.last_peak == 32768);
    CHECK(std::abs(stats.last_rms - std::sqrt((32768.0 * 32768 + 32767.0 * 32767) / 3)) < 0.001);
    CHECK(arisa_audio_read(engine.get(), output, 4) == 4);
    CHECK(output[0] == 0 && output[1] == 128 && output[2] == 0 && output[3] == 0);
    CHECK(arisa_audio_write(engine.get(), input, 4) == 0);
    CHECK(arisa_audio_read(engine.get(), output, 6) == 6);
    CHECK(output[0] == 255 && output[1] == 127 && output[2] == 0 && output[3] == 128);
    CHECK(arisa_audio_read(engine.get(), output, 1) == -1);
    std::unique_ptr<void, decltype(&arisa_audio_destroy)> filtered(arisa_audio_create(3, 1), arisa_audio_destroy);
    CHECK(filtered && arisa_audio_write(filtered.get(), input, 6) == 0);
    CHECK(arisa_audio_read(filtered.get(), output, 6) == 6);
    const uint8_t quiet[] = {20, 0, 30, 0};
    CHECK(arisa_audio_write(filtered.get(), quiet, 4) == 0);
    CHECK(arisa_audio_read(filtered.get(), output, 4) == 4);
    CHECK(output[0] != quiet[0] || output[1] != quiet[1]);
    std::atomic<bool> failed{false};
    auto exercise = [&] {
        uint8_t sample[2];
        for (int i = 0; i < 10000; ++i) {
            const int result = arisa_audio_write(engine.get(), input, 2);
            if (result != 0 && result != -2) failed = true;
            if (arisa_audio_read(engine.get(), sample, 2) < 0) failed = true;
        }
    };
    std::thread first(exercise), second(exercise);
    first.join(); second.join();
    CHECK(!failed);
    return 0;
}
