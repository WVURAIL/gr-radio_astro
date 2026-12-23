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


class dedisperse_search(gr.interp_block):
    """
    Remove the dispersion of a pulse for several dispersion measures (DMs).

    An input vector is one frame: nt power spectra of vec_length channels, one
    after the other, with the lowest frequency first. For each frame there is
    one output vector for each DM, in the order of dms. It has the sum of all
    channels at each of the nt times. A pulse is highest in the vector whose DM
    is closest to its own.

    The channels are shifted in a circle, so what leaves the frame at the end
    comes back at the start.

    Args:
        vec_length: number of channels in a spectrum
        dms: list of dispersion measures in pc/cm^3
        f_obs: center frequency in MHz
        bw: bandwidth in MHz
        t_int: time from one spectrum to the next in ms
        nt: number of spectra in a frame
    """
    def __init__(self, vec_length=400, dms=(600, 601, 602, 603, 604), f_obs=1400.0, bw=10.0, t_int=0.2, nt=750):
        dms = np.atleast_1d(dms)
        if not len(dms):
            raise ValueError("dms must have at least one dispersion measure")
        gr.interp_block.__init__(self,
            name="dedisperse_search",
            in_sig=[(np.float32, vec_length * nt)],
            out_sig=[(np.float32, nt)],
            interp=len(dms))
        self.vec_length = vec_length
        self.nt = nt
        # The delay in ms is 4148808 * DM / f^2, with f in MHz.
        f_low = f_obs - bw / 2
        frequency = f_low + bw * np.arange(vec_length) / vec_length
        delay = 4148808 / t_int * (1 / f_low**2 - 1 / frequency**2)    # for DM 1, in spectra
        self.shifts = np.rint(np.outer(dms, delay)).astype(int)

    def work(self, input_items, output_items):
        out = output_items[0]
        n_dms = len(self.shifts)
        count = len(out) // n_dms
        time = np.arange(self.nt)[:, None]
        channel = np.arange(self.vec_length)
        for i, frame in enumerate(input_items[0][:count]):
            frame = frame.reshape(self.nt, self.vec_length)
            twice = np.concatenate((frame, frame))    # so that a shifted time is never past the end
            for j, shift in enumerate(self.shifts):
                out[i * n_dms + j] = twice[time + (-shift) % self.nt, channel].sum(axis=1, dtype=float)
        return count * n_dms
