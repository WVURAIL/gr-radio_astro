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

from pathlib import Path
import shutil
import tempfile
from unittest.mock import patch

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import hdf5_sink

try:
    import h5py
except ImportError:
    h5py = None


class qa_hdf5_sink(gr_unittest.TestCase):

    def setUp(self):
        if h5py is None:
            self.skipTest("h5py is not installed")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.filename = str(Path(folder.name) / "sky.h5")

    def sink(self, intype=float, n_inputs=1, save="True"):
        block = hdf5_sink(intype, n_inputs, 4, save, self.filename, "A180E40", 1414e6, 10e6 / 4, "test")
        self.addCleanup(block.h5.close)
        return block

    def read(self, name):
        """Read a copy of the file, as it would be left if the program stopped now."""
        copy = self.filename + ".copy"
        shutil.copyfile(self.filename, copy)
        with h5py.File(copy, "r") as recording:
            return recording[name][:]

    def test_hdf5_recording_preserves_vectors_and_frequency_metadata(self):
        spectra = np.arange(80, dtype=np.float32).reshape(20, 4)
        sink = self.sink()
        flow = gr.top_block()
        flow.connect(blocks.vector_source_f(spectra.ravel().tolist(), False, 4), sink)
        flow.run()
        sink.h5.flush()
        with h5py.File(self.filename, "r") as recording:
            np.testing.assert_array_equal(recording["spectrum"][:], spectra)
            self.assertEqual(recording["timestamp"].shape, (20, 1))
            self.assertTrue(np.all(np.isfinite(recording["timestamp"][:])))
            self.assertEqual(recording.attrs["pointing"], "A180E40")
            self.assertEqual(recording.attrs["freq_start"], 1414e6)
            self.assertEqual(recording.attrs["freq_step"], 10e6 / 4)

    def test_file_is_complete_while_the_flowgraph_runs(self):
        block = self.sink()
        self.assertEqual(self.read("spectrum").shape, (0, 4))
        for count in (2, 1):
            block.work([np.ones((count, 4), np.float32)], [])
        self.assertEqual(self.read("spectrum").shape, (3, 4))

    def test_pause(self):
        block = self.sink(save="False")
        rows = np.arange(12, dtype=np.float32).reshape(3, 4)
        self.assertEqual(block.work([rows], []), 3)
        self.assertEqual(self.read("timestamp").shape, (0, 1))
        block.set_save_toggle("True")
        block.work([rows[1:]], [])
        block.set_save_toggle("False")
        block.work([rows], [])
        np.testing.assert_array_equal(self.read("spectrum"), rows[1:])

    def test_vectors_of_all_inputs_stay_together(self):
        first = np.arange(12).reshape(3, 4) * (1 + 1j)
        second = -first
        expected = np.stack((first, second), axis=1).reshape(-1, 4)
        for division in ([3], [1, 2], [1, 1, 1]):
            block = self.sink(complex, 2)
            start = 0
            for count in division:
                block.work([data[start:start + count].astype(np.complex64) for data in (first, second)], [])
                start += count
            np.testing.assert_array_equal(self.read("spectrum"), expected)
            np.testing.assert_array_equal(self.read("input")[:, 0], [0, 1, 0, 1, 0, 1])
            block.h5.close()

    def test_missing_folder(self):
        self.filename = str(Path(self.filename).parent / "new folder" / "sky.h5")
        self.sink().work([np.ones((1, 4), np.float32)], [])
        self.assertEqual(self.read("spectrum").shape, (1, 4))

    def test_recording_goes_on_after_a_failed_write(self):
        block = self.sink()
        for value, problem in ((1, None), (2, OSError("full")), (3, RuntimeError("full")), (4, None)):
            with patch.object(h5py.File, "flush", side_effect=problem):
                self.assertEqual(block.work([np.full((1, 4), value, np.float32)], []), 1)
        block.h5.flush()
        np.testing.assert_array_equal(self.read("spectrum")[:, 0], [1, 4])
        self.assertEqual(self.read("timestamp").shape, (2, 1))

    def test_unknown_type(self):
        with self.assertRaisesRegex(ValueError, "complex, float or int"):
            self.sink(str)


class qa_without_h5py(gr_unittest.TestCase):

    def test_message_says_what_to_install(self):
        with patch.dict(hdf5_sink.__init__.__globals__, h5py=None):
            with self.assertRaisesRegex(ImportError, "python3-h5py"):
                hdf5_sink(float, 1, 4, "True", "never.h5")


if __name__ == '__main__':
    gr_unittest.run(qa_hdf5_sink)
