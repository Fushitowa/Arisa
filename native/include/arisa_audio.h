#pragma once
#include <stdint.h>

#if defined(_WIN32)
#  if defined(ARISA_NATIVE_BUILD)
#    define ARISA_API __declspec(dllexport)
#  else
#    define ARISA_API __declspec(dllimport)
#  endif
#else
#  define ARISA_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* PCM is signed, 16-bit, mono, little endian, at 16 kHz. */
typedef struct arisa_audio_stats {
    uint64_t total_samples;
    double last_rms;
    int32_t last_peak;
    uint32_t queued_samples;
} arisa_audio_stats;

ARISA_API uint32_t arisa_native_abi_version(void);
/* The caller owns the handle and must stop all calls before destroying it. */
ARISA_API void* arisa_audio_create(uint32_t capacity_samples, int32_t filter_enabled);
ARISA_API void arisa_audio_destroy(void* handle);
/* Status 0 means success, -1 invalid input, -2 buffer full, -3 internal error. */
ARISA_API int32_t arisa_audio_write(void* handle, const uint8_t* pcm, uint32_t bytes);
/* Returns bytes read or a negative status. A read never splits a sample. */
ARISA_API int32_t arisa_audio_read(void* handle, uint8_t* output, uint32_t capacity_bytes);
ARISA_API int32_t arisa_audio_get_stats(void* handle, arisa_audio_stats* stats);

#ifdef __cplusplus
}
#endif
