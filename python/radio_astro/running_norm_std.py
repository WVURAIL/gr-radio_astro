#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2025 Kevin Bandura.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr

class running_norm_std(gr.sync_block):
    """
    Standard deviation of the last running_length vectors, element by element.

    At the start it uses the vectors received so far, so the first output is
    zero.

    Args:
        intype: complex, float or int
        vec_length: number of values in a vector
        running_length: number of vectors in the standard deviation
    """
    def __init__(self, intype, vec_length, running_length ):
        if intype == complex:
            datatype = np.complex64
        elif intype == float:
            datatype = np.float32
        elif intype == int:
            datatype = np.int32
        else:
            raise ValueError("intype must be complex, float or int")
        if running_length < 1:
            raise ValueError("running_length must be 1 or more")
        gr.sync_block.__init__(self,
            name="running_norm_std",
            in_sig=[(datatype, int(vec_length))],
            out_sig=[(datatype, int(vec_length))])
        self.datatype = datatype
        self.running_length = running_length
        self.vec_length = vec_length
        self.data_history = np.zeros((self.running_length, self.vec_length), dtype=self.datatype)
        self.history_count = 0
        self.start_count = 0


    def work(self, input_items, output_items):
        out = output_items[0].reshape(-1, self.vec_length)
        for row, in0 in enumerate(input_items[0]):
            self.data_history[self.history_count] = in0
            self.history_count += 1
            if self.history_count == self.running_length:
                self.history_count = 0
            if self.start_count < self.running_length:
                self.start_count += 1
            out[row] = self.data_history[:self.start_count].std(axis=0)
        return len(out)
