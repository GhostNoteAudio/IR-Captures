"""Build a minimum-phase .wav IR from every .spectrum file.

A port of Capture Assistant's IR export (CaptureAssistant/app.js exportImpulseResponse,
with dsp.js applyFrequencySmoothing, buildMinimumPhaseIRFromMag, truncateAndWindowIR
and encodeWav24), starting from the magnitudes in the .spectrum file:

    1. magnitudes to dB. Off by default, since Capture Assistant smooths before it writes
       a .spectrum file: smoothing over a raised-cosine window whose width grows with
       log2 of the bin number (nothing below 25 Hz at this FFT size, fading in to 55 Hz)
    2. minimum phase from the Hilbert transform of the log magnitude; inverse FFT
    3. cut to the IR length, with a quarter-cosine fade over the last 10 %
    4. peak-normalised, written as 24-bit mono PCM

Usage (from the repository root):
    python tools/spectrum_to_wav.py [source folder] [output folder] [smoothing percent]
"""

import os
import struct
import sys

import numpy as np

SOURCE_DIR = "Data-Spectrum-Impedance-Corrected"
OUTPUT_DIR = "Data-Wav-Impedance-Corrected"
SMOOTHING = 0  # percent, the Smoothing slider; 0 because a .spectrum file is already smoothed
IR_LENGTH = 2048  # samples, the IR Size the original captures were exported at
FLOOR = 1e-12
SMOOTHING_START = {1024: 50, 2048: 50, 4096: 50, 8192: 30, 16384: 25, 32768: 20}  # Hz, by FFT size


def read_spectrum(path):
    with open(path, "rb") as file:
        lines = file.read().decode("ascii").split("\r\n")
    return int(lines[0]), np.array([float(line) for line in lines[1:]])


def smoothing_weights(bins, rate, percent):
    """weights[j, i]: the weight bin i gives its neighbours j bins away. None if no smoothing."""
    if percent <= 0:
        return None
    fft_size = 2 * bins
    start = SMOOTHING_START.get(fft_size, 50)
    end = start + 30
    index = np.arange(bins)
    frequency = index * rate / fft_size
    fade = np.clip((frequency - start) / (end - start), 0.0, 1.0)
    strength = (percent / 100.0) * 4 * fade * fade * (3 - 2 * fade)
    width = np.log2(1 + index) * strength
    weights = np.zeros((100, bins))
    weights[0] = 1.0
    wide = width > 1
    for j in range(1, 100):
        dx = np.where(wide, j * np.pi / np.where(wide, width, 1.0), np.inf)
        weights[j] = np.where(dx <= np.pi, 0.5 * (1 + np.cos(np.minimum(dx, np.pi))), 0.0)
    reach = np.nonzero(weights.any(axis=1))[0].max() + 1
    return weights[:reach]


def smooth(db, weights):
    if weights is None:
        return db
    bins = len(db)
    total = db.copy()
    weight = np.ones(bins)
    for j in range(1, len(weights)):
        w = weights[j]
        total[j:] += w[j:] * db[:-j]
        weight[j:] += w[j:]
        total[:-j] += w[:-j] * db[j:]
        weight[:-j] += w[:-j]
    return total / weight


def minimum_phase_ir(db):
    """The IR whose magnitude is db and whose phase is minimum; as long as the FFT."""
    bins = len(db)
    size = 2 * bins
    # Bin 0 is not a measurement: DC takes bin 1's level, and Nyquist the last bin's.
    half = np.concatenate(([db[1]], db[1:], [db[-1]]))
    magnitude = np.maximum(FLOOR, 10.0 ** (half / 20.0))
    log_magnitude = np.concatenate((np.log(magnitude), np.log(magnitude[bins - 1:0:-1])))

    analytic = np.fft.fft(log_magnitude)
    analytic[bins + 1:] = 0
    analytic[1:bins] *= 2
    phase = -np.fft.ifft(analytic).imag[:bins + 1]

    response = np.zeros(size, dtype=complex)
    response[:bins + 1] = magnitude * np.exp(1j * phase)
    response[bins + 1:] = np.conj(response[bins - 1:0:-1])
    return np.fft.ifft(response).real


def truncate_and_window(ir, length):
    out = np.zeros(length)
    count = min(length, len(ir))
    out[:count] = ir[:count]
    start = int(length * 0.9)
    fade = max(1, length - start)
    out[start:] *= np.cos((np.arange(start, length) - start) / fade * np.pi / 2)
    return out


def normalised(ir):
    return ir / max(FLOOR, np.abs(ir).max())


def write_wav24(path, samples, rate):
    samples = np.clip(samples, -1.0, 1.0)
    values = np.where(samples < 0, np.floor(samples * 0x800000 + 0.5), np.floor(samples * 0x7FFFFF + 0.5)).astype("<i4")
    data = values.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    header = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 3, 3, 24)
    header += b"data" + struct.pack("<I", len(data))
    with open(path, "wb") as file:
        file.write(header + data)


def ir_from_spectrum(rate, values, weights, length=IR_LENGTH):
    db = 20.0 * np.log10(np.maximum(values, FLOOR))
    ir = minimum_phase_ir(smooth(db, weights))
    return normalised(truncate_and_window(normalised(ir), length))


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else SOURCE_DIR
    output = sys.argv[2] if len(sys.argv) > 2 else OUTPUT_DIR
    percent = float(sys.argv[3]) if len(sys.argv) > 3 else SMOOTHING
    if not os.path.isdir(source):
        sys.exit("Run this from the repository root: %s not found" % source)

    weights = {}  # by (bins, sample rate)
    count = 0
    for folder, _, names in sorted(os.walk(source)):
        target = os.path.join(output, os.path.relpath(folder, source))
        os.makedirs(target, exist_ok=True)
        for name in sorted(names):
            if not name.endswith(".spectrum"):
                continue
            rate, values = read_spectrum(os.path.join(folder, name))
            key = (len(values), rate)
            if key not in weights:
                weights[key] = smoothing_weights(len(values), rate, percent)
            ir = ir_from_spectrum(rate, values, weights[key])
            write_wav24(os.path.join(target, name[:-len(".spectrum")] + ".wav"), ir, rate)
            count += 1
    print("%d files written to %s (smoothing %g %%, %d samples)" % (count, output, percent, IR_LENGTH))


if __name__ == "__main__":
    main()
