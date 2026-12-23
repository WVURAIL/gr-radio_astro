#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2019 Andrew Dyck.
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr
from ._pulse_search import spectrum


class periodic_detection(gr.decim_block):
    """
    Search dedispersed time series for a pulsar with a known pulse rate.

    The inputs are a signal and noise from dedisperse_search: for each frame,
    one vector for each dispersion measure (DM). The block takes the Fourier
    transform of each vector. A pulsar has peaks in it at its pulse rate and
    the multiples of that, the harmonics. The block averages sections of the
    transform that end at the harmonics, and compares the highest value with
    the noise. If the ratio is above the threshold for any DM, the block prints
    PULSAR DETECTED and the output is the magnitude of the Fourier transform
    with the highest ratio. Otherwise it prints NO PULSAR DETECTED and the
    output is zeros.

    Args:
        nt: number of spectra in a frame, which is the length of a vector
        n_dms: number of DMs
        rate: pulses in one second
        t_int: time from one spectrum to the next in ms
        harmonics: number of harmonics to average
        first: number of harmonics to leave out at the start
        threshold: signal-to-noise ratio of a detection
    """
    def __init__(self, nt=750, n_dms=200, rate=200.0, t_int=0.2, harmonics=3, first=0, threshold=10.0):
        gr.decim_block.__init__(self,
            name="periodic_detection",
            in_sig=[(np.float32, nt), (np.float32, nt)],
            out_sig=[(np.float32, nt)],
            decim=n_dms)
        self.n_dms = n_dms
        self.threshold = threshold
        # Harmonic k is at the sample k * rate * (length of a frame in seconds) of the transform.
        self.edges = np.rint(rate * nt * t_int / 1000 * (first + np.arange(harmonics + 1))).astype(int)
        if self.edges[1] <= self.edges[0]:
            raise ValueError("a frame must be longer than one pulse period")
        if self.edges[-1] >= nt:
            raise ValueError("the harmonics go past the end of the spectrum")

    def fold(self, spectra):
        """Average the sections, lined up at their upper ends."""
        size = self.edges[1] - self.edges[0]
        total = np.zeros((len(spectra), size))
        for a, b in zip(self.edges[:-1], self.edges[1:]):
            n = min(size, b - a)
            total[:, size - n:] += spectra[:, 1 + b - n:1 + b]
        return total / (len(self.edges) - 1)

    def work(self, input_items, output_items):
        out = output_items[0]
        for i in range(len(out)):
            rows = slice(i * self.n_dms, (i + 1) * self.n_dms)
            spectra = spectrum(input_items[0][rows])
            signal, noise = self.fold(spectra), self.fold(spectrum(input_items[1][rows]))
            with np.errstate(divide="ignore", invalid="ignore"):
                ratio = (signal.max(axis=1) - noise.mean(axis=1)) / noise.std(axis=1)
            ratio[np.ptp(input_items[1][rows], axis=1) == 0] = 0    # no noise to compare with
            found = ratio.max() > self.threshold
            out[i] = spectra[ratio.argmax()] if found else 0
            print("PULSAR DETECTED" if found else "NO PULSAR DETECTED", flush=True)
        return len(out)
