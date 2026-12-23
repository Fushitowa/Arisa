"""Compare wake-frame PCM conversion with the optional native round trip."""

import argparse
import array
import math
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from native_audio import NativeAudioProcessor


def python_metrics(frame):
    samples = array.array("h")
    samples.frombytes(frame)
    if sys.byteorder != "little":
        samples.byteswap()
    peak = max(map(abs, samples), default=0)
    rms = math.sqrt(sum(value * value for value in samples) / len(samples)) if samples else 0
    return frame, peak, rms


def measure(function, frame, iterations):
    samples = []
    for _ in range(5):
        start = time.perf_counter()
        for _ in range(iterations):
            function(frame)
        samples.append((time.perf_counter() - start) * 1e6 / iterations)
    return statistics.median(samples)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=2000)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("iterations must be positive")
    frame = array.array("h", ((i * 97 % 12000) - 6000 for i in range(4000))).tobytes()
    if sys.byteorder != "little":
        samples = array.array("h")
        samples.frombytes(frame)
        samples.byteswap()
        frame = samples.tobytes()
    print(f"Frame: {len(frame)} bytes, {args.iterations} iterations per run, median of 5")
    view = memoryview(frame)
    print(f"PCM memoryview to bytes: {measure(bytes, view, args.iterations):.2f} us/frame")
    print(f"Python RMS and peak: {measure(python_metrics, frame, args.iterations):.2f} us/frame")
    native = NativeAudioProcessor.try_create(filter_enabled=False)
    if native is None:
        print("Native library unavailable. Build and install it first.")
        return 1
    with native:
        print(f"Native round trip with RMS and peak: {measure(native.process, frame, args.iterations):.2f} us/frame")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
