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
from ._pulse_search import matched_filter, peaks, spectrum


class spectral_detection(gr.decim_block):
    """
    Search dedispersed time series for a pulsar with an unknown pulse rate.

    The inputs are a signal and noise from dedisperse_search: for each frame,
    one vector for each dispersion measure (DM). The block takes the Fourier
    transform of each vector, smooths it with a Gaussian matched filter and
    compares the mean height of its peaks with the noise. If the ratio is above
    the threshold for any DM, the block prints PULSAR DETECTED and the output is
    the signal vector with the highest ratio. Otherwise it prints NO PULSAR
    DETECTED and the output is zeros.

    A peak must be ten times the mean of the smoothed transform. For a DM with
    fewer peaks than the first one, the block lowers that level step by step.

    Args:
        nt: number of spectra in a frame, which is the length of a vector
        n_dms: number of DMs
        width: length of the matched filter in samples
        sigma: standard deviation of the filter in samples
        threshold: signal-to-noise ratio of a detection
    """
    def __init__(self, nt=750, n_dms=200, width=25, sigma=0.9, threshold=10.0):
        gr.decim_block.__init__(self,
            name="spectral_detection",
            in_sig=[(np.float32, nt), (np.float32, nt)],
            out_sig=[(np.float32, nt)],
            decim=n_dms)
        self.n_dms = n_dms
        self.pulse = matched_filter(width, sigma)
        self.threshold = threshold

    def ratios(self, signal, noise):
        """Return the signal-to-noise ratio of the peaks for each DM."""
        s = np.array([np.convolve(x, self.pulse, mode="same") for x in spectrum(signal)])
        n = np.array([np.convolve(x, self.pulse, mode="valid") for x in spectrum(noise)])
        level = 10 * s.mean(axis=1)
        wanted = len(peaks(s[0], level[0]))
        for i in range(len(s)):
            # lower the level until this DM has as many peaks as the first one
            for c in range(3, 10):
                if len(peaks(s[i], level[i])) >= wanted:
                    break
                level[i:] = 20 / c * s[i:].mean(axis=1)
        found = [peaks(x, y) for x, y in zip(s, level)]
        height = np.array([x.mean() if len(x) else 0 for x in found])
        return (height - n.mean(axis=1)) / n.std(axis=1)

    def work(self, input_items, output_items):
        out = output_items[0]
        for i in range(len(out)):
            rows = slice(i * self.n_dms, (i + 1) * self.n_dms)
            signal = input_items[0][rows]
            ratio = self.ratios(signal, input_items[1][rows])
            found = ratio.max() > self.threshold
            out[i] = signal[ratio.argmax()] if found else 0
            print("PULSAR DETECTED" if found else "NO PULSAR DETECTED", flush=True)
        return len(out)
