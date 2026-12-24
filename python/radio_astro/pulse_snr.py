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


class pulse_snr(gr.sync_block):
    """
    Signal-to-noise ratio of the pulses in dedispersed time series.

    The inputs are a signal and noise, as vectors of nt samples. The output is
    one number for each pair of vectors: the mean height of the pulses above the
    noise, divided by the standard deviation of the noise. Both are smoothed
    with a Gaussian matched filter first. The number is 0 if there is no peak.

    Args:
        nt: number of spectra in a frame, which is the length of a vector
        width: length of the matched filter in samples, about one pulse period
        sigma: standard deviation of a pulse in samples
    """
    def __init__(self, nt=750, width=25, sigma=2.0):
        gr.sync_block.__init__(self,
            name="pulse_snr",
            in_sig=[(np.float32, nt), (np.float32, nt)],
            out_sig=[np.float32])
        self.pulse = matched_filter(width, sigma)

    def work(self, input_items, output_items):
        out = output_items[0]
        for i in range(len(out)):
            out[i] = snr(input_items[0][i], input_items[1][i], self.pulse)
        return len(out)
