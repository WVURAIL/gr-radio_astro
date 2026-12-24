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

class power_spectrum(gr.sync_block):
    """
    Power spectrum of each vector of samples: |FFT(x)|^2.

    Channel 0 is the center frequency, as the FFT gives it. The output is
    complex with an imaginary part of zero.

    Args:
        vec_length: number of samples in a vector and of channels in a spectrum
    """
    def __init__(self, vec_length):
        gr.sync_block.__init__(self,
            name="power_spectrum",
            in_sig=[(np.complex64, vec_length)],
            out_sig=[(np.complex64, vec_length)])
        self.vec_length = vec_length

    def work(self, input_items, output_items):
        out = output_items[0]
        ft_in = np.fft.fft(input_items[0].reshape(-1, self.vec_length))
        out[:] = (ft_in*ft_in.conj()).reshape(out.shape)
        return len(out)
