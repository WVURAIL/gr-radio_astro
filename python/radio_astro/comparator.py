#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2025 Kevin Bandura.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr

class comparator(gr.sync_block):
    """
    Compare each sample with a level: 1 if it is above the level, 0 if not.

    Args:
        level: the level, in the units of the input
    """
    def __init__(self, level=1000):
        gr.sync_block.__init__(self,
            name="comparator",
            in_sig=[np.float32, ],
            out_sig=[np.int32, ])
        self.level = level


    def work(self, input_items, output_items):
        output_items[0][:] = input_items[0] > self.level
        return len(output_items[0])

    def set_level(self, level):
        self.level = level
