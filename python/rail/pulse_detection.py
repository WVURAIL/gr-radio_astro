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
from ._pulse_search import matched_filter, snr


class pulse_detection(gr.decim_block):
    """
    Search dedispersed time series for pulses.

    The inputs are a signal and noise from dedisperse_search: for each frame,
    one vector for each dispersion measure (DM). The block finds the
    signal-to-noise ratio of the pulses at each DM, as pulse_snr does. If it is
    above the threshold for two or more DMs, the block prints PULSAR DETECTED
    and the output is the signal vector with the highest ratio. Otherwise it
    prints NO PULSAR DETECTED and the output is zeros.

    Args:
        nt: number of spectra in a frame, which is the length of a vector
        n_dms: number of DMs
        width: length of the matched filter in samples, about one pulse period
        sigma: standard deviation of a pulse in samples
        threshold: signal-to-noise ratio of a detection
    """
    def __init__(self, nt=750, n_dms=5, width=25, sigma=2.0, threshold=10.0):
        if n_dms < 2:
            raise ValueError("n_dms must be 2 or more")
        gr.decim_block.__init__(self,
            name="pulse_detection",
            in_sig=[(np.float32, nt), (np.float32, nt)],
            out_sig=[(np.float32, nt)],
            decim=n_dms)
        self.n_dms = n_dms
        self.pulse = matched_filter(width, sigma)
        self.threshold = threshold

    def work(self, input_items, output_items):
        out = output_items[0]
        for i in range(len(out)):
            rows = slice(i * self.n_dms, (i + 1) * self.n_dms)
            signal, noise = input_items[0][rows], input_items[1][rows]
            ratio = np.array([snr(s, n, self.pulse) for s, n in zip(signal, noise)])
            found = (ratio > self.threshold).sum() > 1
            out[i] = signal[ratio.argmax()] if found else 0
            print("PULSAR DETECTED" if found else "NO PULSAR DETECTED", flush=True)
        return len(out)
