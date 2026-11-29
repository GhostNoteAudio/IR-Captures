"""Apply a speaker-impedance response to every .spectrum file.

The speaker model is the one in IR Workshop / IR Play
(IRWorkshop2/cpp/shared/dsp/master/MasterModules.cpp, SpeakerImpedanceModule):

    Z(f) = R + (Rp || L || C) + Rh * s / (1 + s),   s = (j f / fc)^n
    H(f) = Z / (Z + Rs) * (R + Rs) / R              (0 dB at DC, where Z = R)

R is the voice coil's resistance, the parallel RLC the resonance (Rp chosen so that
|Z| at the resonance is the peak impedance), Rh = HF impedance - R, fc the crossover,
n the HF slope over 6.0206 dB/oct, and Rs the amp's output impedance.

A .spectrum file is text: the sample rate on line 1, then 8192 linear magnitudes, value k
at k * rate / 16384 Hz. Each magnitude is multiplied by |H| at its frequency.

Usage (from the repository root):
    python tools/apply_impedance_correction.py
"""

import cmath
import math
import os
import sys

# The curve, as set on the Speaker Impedance graph.
RESISTANCE = 6.1  # ohms, the voice coil (the dashed line)
RESONANCE = 83.0  # Hz
PEAK = 80.0  # ohms, |Z| at the resonance
Q = 3.1
CROSSOVER = 6600.0  # Hz
SLOPE = 4.7  # dB/oct
HF = 43.0  # ohms, |Z| far above the crossover
SOURCE = 8.0  # ohms, the amp's output impedance

SOURCE_DIR = "Data-Spectrum"
OUTPUT_DIR = "Data-Spectrum-Impedance-Corrected"
ADJUSTMENT_FILE = "Impedance-Adjustment.spectrum"
FFT_SIZE = 16384  # a .spectrum file holds its lower half: 8192 bins
BINS = FFT_SIZE // 2


class SpeakerCircuit:
    """SpeakerCircuit and CircuitOf, as in MasterModules.cpp."""

    def __init__(self):
        self.resistance = RESISTANCE
        self.source = SOURCE
        self.rise = max(0.0, HF - RESISTANCE)
        self.corner = CROSSOVER
        self.order = SLOPE / 6.0206
        w0 = 2.0 * math.pi * RESONANCE
        rise0 = self.rise_at(RESONANCE)
        self.rp = max(0.1, math.sqrt(max(0.0, PEAK * PEAK - rise0.imag * rise0.imag)) - RESISTANCE - rise0.real)
        self.l = self.rp / (w0 * Q)
        self.c = Q / (w0 * self.rp)

    def rise_at(self, frequency):
        s = cmath.rect((frequency / self.corner) ** self.order, self.order * math.pi / 2.0)
        return self.rise * s / (1.0 + s)

    def impedance_at(self, frequency):
        w = 2.0 * math.pi * max(frequency, 1e-3)
        tank = 1.0 / (1.0 / self.rp + 1.0 / (1j * w * self.l) + 1j * w * self.c)
        return self.resistance + tank + self.rise_at(frequency)

    def response_at(self, frequency):
        z = self.impedance_at(frequency)
        return z / (z + self.source) * ((self.resistance + self.source) / self.resistance)


def check(circuit):
    """The same checks IR Workshop's plugin tests make of the model."""
    assert abs(abs(circuit.impedance_at(0.01)) - RESISTANCE) < 0.05, "impedance at DC is the resistance"
    assert abs(abs(circuit.impedance_at(RESONANCE)) / PEAK - 1.0) < 0.02, "impedance at resonance is the peak"
    assert abs(abs(circuit.impedance_at(1e8)) / HF - 1.0) < 0.02, "impedance far up is the HF impedance"
    assert abs(abs(circuit.response_at(0.01)) - 1.0) < 1e-3, "the response is 0 dB at DC"


def read_spectrum(path):
    with open(path, "rb") as file:
        lines = file.read().decode("ascii").split("\r\n")
    return int(lines[0]), [float(line) for line in lines[1:]]


def write_spectrum(path, rate, values):
    # As the originals: CRLF between lines, 8 decimals, no newline after the last value.
    text = "\r\n".join([str(rate)] + ["%.8f" % value for value in values])
    with open(path, "wb") as file:
        file.write(text.encode("ascii"))


def adjustment_for(circuit, rate):
    return [abs(circuit.response_at(bin * rate / FFT_SIZE)) for bin in range(BINS)]


def main():
    if not os.path.isdir(SOURCE_DIR):
        sys.exit("Run this from the repository root: %s not found" % SOURCE_DIR)
    circuit = SpeakerCircuit()
    check(circuit)

    adjustments = {}  # by sample rate
    count = 0
    for folder, _, names in sorted(os.walk(SOURCE_DIR)):
        target = os.path.join(OUTPUT_DIR, os.path.relpath(folder, SOURCE_DIR))
        os.makedirs(target, exist_ok=True)
        for name in sorted(names):
            if not name.endswith(".spectrum"):
                continue
            rate, values = read_spectrum(os.path.join(folder, name))
            if len(values) != BINS:
                sys.exit("%s: %d values, expected %d" % (os.path.join(folder, name), len(values), BINS))
            if rate not in adjustments:
                adjustments[rate] = adjustment_for(circuit, rate)
            gains = adjustments[rate]
            write_spectrum(os.path.join(target, name), rate, [value * gain for value, gain in zip(values, gains)])
            count += 1

    for rate, gains in adjustments.items():
        name = ADJUSTMENT_FILE if len(adjustments) == 1 else ADJUSTMENT_FILE.replace(".spectrum", "-%d.spectrum" % rate)
        write_spectrum(name, rate, gains)
    print("%d files written to %s (sample rates: %s)" % (count, OUTPUT_DIR, ", ".join(str(rate) for rate in adjustments)))


if __name__ == "__main__":
    main()
