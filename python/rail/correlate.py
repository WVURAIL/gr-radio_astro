#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2020 DSPIRA.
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


class correlate(gr.sync_block):
    """
    Correlate spectra: x_i * conj(x_j) in each channel, for all pairs with i <= j.

    Each output vector holds one spectrum for each pair, in the order (0, 0),
    (0, 1), ... (0, n - 1), (1, 1), ... (n - 1, n - 1).

    Args:
        n_inputs: number of inputs
        vec_length: number of channels in a spectrum
    """

    def __init__(self, n_inputs, vec_length):
        gr.sync_block.__init__(self,
            name="correlate",
            in_sig=n_inputs * [(np.complex64, vec_length)],
            out_sig=[(np.complex64, vec_length * (n_inputs + 1) * n_inputs // 2)])
        self.n_inputs = n_inputs
        self.vec_length = vec_length
        self.in1_indices, self.in2_indices = np.triu_indices(n_inputs)
        self.out_size = self.in1_indices.size

    def work(self, input_items, output_items):
        out = output_items[0]
        count = min(len(out), *(len(stream) for stream in input_items))
        spectra = [stream[:count].reshape(count, self.vec_length) for stream in input_items]
        products = out[:count].reshape(count, self.out_size, self.vec_length)
        for pair, (i, j) in enumerate(zip(self.in1_indices, self.in2_indices)):
            products[:, pair, :] = spectra[i] * spectra[j].conjugate()
        return count
