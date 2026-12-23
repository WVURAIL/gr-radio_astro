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
from ._spectrum_file import create_file


class chart_recorder(gr.sync_block):
    """
    Draw a signal on a chart from left to right, like a paper chart recorder.

    Each output vector is the whole chart. At its end the pen returns to the
    left and writes over the oldest samples.

    Args:
        scan_length: number of samples on the chart
        chart_run: 1 to draw, 0 to hold the chart as it is
        save_to_file: 1 to save the chart once
        prefix: folder and start of the file name; the date, the time and
            "_continuum.csv" are added to it
        integration_time: time between two samples, in seconds
    """
    def __init__(self, scan_length, chart_run, save_to_file, prefix, integration_time):
        self.scan_length = int(scan_length)
        gr.sync_block.__init__(self,
            name="chart_recorder",
            in_sig=[np.float32],
            out_sig=[(np.float32, self.scan_length)])
        self.integration_time = integration_time
        self.chart_run = chart_run
        self.save_to_file = save_to_file
        self.prefix = prefix
        self.i = 0
        self.output_array = np.zeros(self.scan_length)
        self.time_values = np.arange(self.scan_length) * integration_time

    def work(self, input_items, output_items):
        charts = output_items[0].reshape(-1, self.scan_length)
        for sample, chart in zip(input_items[0], charts):
            if self.chart_run == 1:
                self.output_array[self.i] = sample
                self.i = (self.i + 1) % self.scan_length
            chart[:] = self.output_array
            if self.save_to_file == 1:
                self.save_to_file = 0
                self._save()
        return len(output_items[0])

    def _save(self):
        try:
            with create_file(self.prefix, "_continuum.csv") as stream:
                np.savetxt(stream, np.column_stack((self.time_values, self.output_array)), delimiter=",")
            self.textfilename = stream.name
        except OSError as problem:      # such as a full disk; the flowgraph goes on
            print("Chart not saved:", problem)

    def start_run(self, chart_run):
        self.chart_run = chart_run

    def save_file(self, save_to_file):
        # A push button sends 1 when it is pressed and 0 when it is released.
        if save_to_file == 1:
            self.save_to_file = 1
