#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2020 Kevin Bandura.
#
# This is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3, or (at your option)
# any later version.
#
# This software is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this software; see the file COPYING.  If not, write to
# the Free Software Foundation, Inc., 51 Franklin Street,
# Boston, MA 02110-1301, USA.
#


import numpy as np
from gnuradio import gr


class integration(gr.basic_block):
    """
    Average groups of spectra, channel by channel.

    One mean spectrum comes out for every n_integrations spectra. The groups
    do not overlap.

    Args:
        vec_length: number of channels in a spectrum
        n_integrations: number of spectra in a mean; it can change while the
            flowgraph runs
    """

    def __init__(self, vec_length, n_integrations):
        self.vec_length = int(vec_length)
        gr.basic_block.__init__(self,
            name="integration",
            in_sig=[(np.float32, self.vec_length)],
            out_sig=[(np.float32, self.vec_length)])
        self._sum = np.zeros(self.vec_length)
        self._count = 0
        self.set_n_integrations(n_integrations)

    def forecast(self, noutput_items, ninputs):
        # The sum is kept here, so any number of spectra is welcome. A whole group would have to
        # fit in GNU Radio's buffer, which cannot grow while the flowgraph runs.
        return [1] * ninputs

    def general_work(self, input_items, output_items):
        spectra = input_items[0].reshape(-1, self.vec_length)
        means = output_items[0].reshape(-1, self.vec_length)
        n = self.n_integrations
        used = produced = 0
        while used < len(spectra) and produced < len(means):
            part = spectra[used:used + max(n - self._count, 0)]
            self._sum += part.sum(axis=0, dtype=np.float64)
            self._count += len(part)
            used += len(part)
            if self._count >= n:
                means[produced] = self._sum / self._count
                produced += 1
                self._sum[:] = 0
                self._count = 0
        self.consume(0, used)
        return produced

    def set_n_integrations(self, n_integrations):
        # A slider in GNU Radio Companion sends floats, such as 11.0.
        n_integrations = int(round(n_integrations))
        if n_integrations < 1:
            raise ValueError("n_integrations must be positive")
        self.n_integrations = n_integrations
        self.set_relative_rate(1, n_integrations)
