#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2025 Kevin Bandura.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr
from ._spectrum_file import create_file

class triggered_save_csv(gr.sync_block):
    """
    Save vectors of samples to a CSV file when a trigger arrives.

    A recording starts with the vector that comes with a trigger of 1. Triggers
    during a recording are ignored. The file has one complex sample on each
    line, is called date and time + notes + "_timestream.csv" and goes to the
    current folder.

    Args:
        save_length: number of vectors in a recording
        vec_length: number of samples in a vector
        notes: text for the file name
    """
    def __init__(self, save_length=20, vec_length=4096, notes="_"):
        if save_length < 1:
            raise ValueError("save_length must be 1 or more")
        gr.sync_block.__init__(self,
            name="triggered_save_csv",
            in_sig=[np.int32, (np.complex64,vec_length)],
            out_sig=None)
        # Define vectors and constants:
        self.triggered = False
        self.saved_samples = 0
        self.vec_length = int(vec_length)
        self.save_length = int(save_length)
        self.notes = notes
        self.output_array = np.zeros((self.save_length, self.vec_length), dtype=np.complex64)


    def work(self, input_items, output_items):
        for trigger, vector in zip(*input_items):
            if trigger == 1:  # Trigger condition
                self.triggered = True
            if self.triggered:
                self.output_array[self.saved_samples] = vector
                self.saved_samples += 1
                if self.saved_samples == self.save_length:
                    self.triggered = False
                    self.saved_samples = 0
                    self._save()
        return len(input_items[0])

    def _save(self):
        try:
            with create_file("", f"_{self.notes}_timestream.csv") as stream:
                np.savetxt(stream, self.output_array.flatten(), delimiter=',')
            self.textfilename = stream.name
            print("Saved", self.textfilename)
        except OSError as problem:      # such as a full disk; the flowgraph goes on
            print("Samples not saved:", problem)
