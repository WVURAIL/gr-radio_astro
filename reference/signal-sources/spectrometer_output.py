#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright 2018 <+YOU OR YOUR COMPANY+>.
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
# Adapted 2026-12-16 for the DSPIRA signal source exercises.
# Original code by John Makous. Batch processing fixes by Dylan Gormley.

import numpy as np
from gnuradio import gr


class spectrometer_output(gr.sync_block):
    """Generate a scalar sinusoid starting at sample index one."""

    def __init__(self, f0_gui, samp_rate, ampl_gui, text_gui, save_button_gui):
        self.i = 0
        self.f0 = f0_gui
        self.samp_rate = samp_rate
        self.ampl = ampl_gui
        self.text = text_gui
        self.save_button = save_button_gui
        gr.sync_block.__init__(self,
            name="spectrometer_output",
            in_sig=None,
            out_sig=[np.float32])

    def work(self, input_items, output_items):
        out0 = output_items[0]

        count = len(out0)
        samples = self.i + np.arange(1, count + 1)
        out0[:] = self.ampl * np.sin(2 * np.pi * self.f0 * samples / self.samp_rate)
        self.i += count
        return count

    def set_save_button(self, f0_gui, ampl_gui, text_gui, save_button_gui):
        if save_button_gui == True:
            print(text_gui)
            self.f0 = f0_gui
            self.ampl = ampl_gui
            self.text = text_gui
            self.save_button = False
