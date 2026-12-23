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


import os
import time

import numpy as np
from gnuradio import gr
try:
    import h5py
except ImportError:
    h5py = None


class hdf5_sink(gr.sync_block):
    """
    Record vectors, such as spectra, in one HDF5 file.

    The file holds the datasets "spectrum" (one vector in each row),
    "timestamp" (when the row arrived, in seconds since 1970) and "input"
    (which input it came from). With several inputs, the vectors that belong
    together follow each other. The other settings are attributes of the file.
    A file with the same name is replaced.

    Args:
        intype: complex, float or int
        n_inputs: number of inputs
        vec_length: number of values in a vector
        save_toggle: the text "True" to record, "False" to pause
        fname: name of the file
        pointing: azimuth and elevation in degrees, such as "A180E40"
        freq_start: frequency of the first channel in Hz
        freq_step: width of a channel in Hz
        notes: anything worth knowing about the observation
    """
    def __init__(self, intype, n_inputs, vec_length, save_toggle, fname='default.h5', pointing = "AZ,EL", freq_start=1419.0e6, freq_step=2.0e3, notes = 'default' ):
        if h5py is None:
            raise ImportError("hdf5_sink needs h5py. On Ubuntu: sudo apt install python3-h5py")
        if intype == complex:
            datatype = np.complex64
        elif intype == float:
            datatype = np.float32
        elif intype == int:
            datatype = np.int32
        else:
            raise ValueError("intype must be complex, float or int")
        gr.sync_block.__init__(self,
            name="hdf5_sink",
            in_sig=n_inputs*[(datatype, vec_length)],
            out_sig=None)
        path = os.path.expanduser(fname)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.h5 = h5py.File(path, 'w')
        self.h5.attrs["file_name"] = fname
        self.h5.attrs["notes"] = notes
        self.h5.attrs["start_time"] = time.time()
        self.h5.attrs["pointing"] = pointing
        self.h5.attrs['freq_start'] = freq_start
        self.h5.attrs["freq_step"] = freq_step
        self.save_toggle = save_toggle
        self.timeDataset = self.h5.create_dataset('timestamp', (0,1), dtype=np.float64, maxshape=(None,1))
        self.inputDataset = self.h5.create_dataset('input', (0,1), dtype=np.float64, maxshape=(None,1))
        self.spectrumDataset = self.h5.create_dataset('spectrum', (0,vec_length), dtype=datatype, maxshape=(None,vec_length), chunks=(1,vec_length))
        self.h5.flush()
        self.n = 0
        self.vec_size = vec_length
        self.n_inputs = n_inputs


    def work(self, input_items, output_items):
        count = len(input_items[0])
        if self.save_toggle == "True" and count:
            rows = np.stack([stream.reshape(count, self.vec_size) for stream in input_items], axis=1)
            first, last = self.n, self.n + count*self.n_inputs
            try:
                for dataset in (self.timeDataset, self.inputDataset, self.spectrumDataset):
                    dataset.resize(last, axis=0)
                self.timeDataset[first:] = time.time()
                self.inputDataset[first:, 0] = np.tile(np.arange(self.n_inputs), count)
                self.spectrumDataset[first:] = rows.reshape(-1, self.vec_size)
                self.h5.flush()     # keeps the recording if the program or the computer stops
                self.n = last
            except (OSError, RuntimeError) as problem:
                # such as a full disk; the flowgraph goes on, and the next vectors use these rows
                print("Vectors not saved:", problem)
        return count

    def set_save_toggle(self, save_toggle):
        self.save_toggle = save_toggle
