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

class vector_moving_average(gr.sync_block):
    """
    Average of the last averaging_length vectors, element by element.

    One average comes out for every vector that goes in. At the start, and
    after a reset, it uses the vectors received since then.

    Args:
        intype: complex, float or int
        vec_length: number of values in a vector
        averaging_length: number of vectors in the average
        reset_integration: the average starts again each time this changes
    """
    def __init__(self, intype, vec_length, averaging_length, reset_integration):
        if intype == complex:
            datatype = np.complex64
        elif intype == float:
            datatype = np.float32
        elif intype == int:
            datatype = np.int32
        else:
            raise ValueError("intype must be complex, float or int")
        if averaging_length < 1:
            raise ValueError("averaging_length must be 1 or more")
        gr.sync_block.__init__(self,
            name="vector moving average",
            in_sig=[(datatype, int(vec_length))],
            out_sig=[(datatype, int(vec_length))])
        self.datatype = datatype
        self.averaging_length = averaging_length
        self.vec_length = vec_length
        self.data_history = np.zeros((self.averaging_length, self.vec_length), dtype=self.datatype)
        self.history_count = 0
        self.start_count = 0
        self.reset_integration = reset_integration
        self._restart = False


    def work(self, input_items, output_items):
        out = output_items[0].reshape(-1, self.vec_length)
        for row, in0 in enumerate(input_items[0]):
            if self._restart:
                self._restart = False
                self.history_count = 0
                self.start_count = 0
            self.data_history[self.history_count] = in0
            self.history_count += 1
            if self.history_count == self.averaging_length:
                self.history_count = 0
            if self.start_count < self.averaging_length:
                self.start_count += 1
            out[row] = self.data_history[:self.start_count].sum(axis=0)/self.start_count
        return len(out)

    def set_reset_integration(self, reset_integration):
        # The value is not used, just the callback. It comes from the display while work may be
        # in the middle of an average, so work starts again itself, at its next vector.
        self._restart = True
