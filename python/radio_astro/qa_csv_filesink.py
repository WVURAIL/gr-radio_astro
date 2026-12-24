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

from datetime import datetime
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import csv_filesink, systemp_calibration


class qa_csv_filesink(gr_unittest.TestCase):

    def sink(self, directory, integration=0, scale=3):
        return csv_filesink(4, 4e6, 1420e6, str(Path(directory) / "horn_"),
                            "True", integration, scale, "180", "40", "test")

    def read_spectra(self, directory):
        return np.array([np.loadtxt(p, delimiter=",")[:, 1]
                         for p in sorted(Path(directory).glob("*.csv"))])

    def test_csv_capture_uses_the_requested_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            block = csv_filesink(4, 4e6, 1420e6, str(Path(directory) / "horn_"),
                                 "True", 0, 1, "0", "90", "test")
            self.assertEqual(block.work([np.array([[1, 2, 3, 4]], np.float32)], []), 1)
            saved = list(Path(directory).glob("horn_*.csv"))
            self.assertEqual(len(saved), 1)
            self.assertTrue(saved[0].name.endswith("_test_0_90_spectrum.csv"))
            np.testing.assert_allclose(np.loadtxt(saved[0], delimiter=","),
                                       [[1418, 1], [1419, 2], [1420, 3], [1421, 4]])

    def test_every_spectrum_saved_even_when_clock_repeats(self):
        with tempfile.TemporaryDirectory() as directory:
            block = self.sink(directory)
            spectra = np.arange(20, dtype=np.float32).reshape(5, 4)
            with patch("gnuradio.radio_astro._spectrum_file.datetime") as clock:
                clock.now.return_value = datetime(2026, 1, 2, 3, 4, 5)
                self.assertEqual(block.work([spectra], []), 5)
                self.assertEqual(block.work([spectra[:1]], []), 1)
            np.testing.assert_array_equal(self.read_spectra(directory), np.concatenate([spectra, spectra[:1]]))

    def test_long_integration_counter_crosses_batch_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            block = self.sink(directory, integration=1)
            spectra = np.arange(28, dtype=np.float32).reshape(7, 4)
            self.assertEqual(block.work([spectra[:2]], []), 2)
            self.assertEqual(block.work([spectra[2:]], []), 5)
            np.testing.assert_array_equal(self.read_spectra(directory), spectra[[2, 5]])
            self.assertEqual(block.N_long_counter, 1)
            block.set_save_toggle("False")
            self.assertEqual(block.work([spectra], []), 7)
            self.assertEqual(block.work([spectra[:0]], []), 0)
            self.assertEqual(len(list(Path(directory).glob("*.csv"))), 2)

    def test_finite_flowgraph_preserves_and_records_every_vector(self):
        with tempfile.TemporaryDirectory() as directory:
            spectra = np.arange(80, dtype=np.float32).reshape(20, 4)
            source = blocks.vector_source_f(spectra.ravel().tolist(), False, 4)
            calibration = systemp_calibration(4, "nocal_nofilter", 10e6, 1419e6,
                                              "", False, "False", "180", "40", "test")
            output = blocks.vector_sink_f(4)
            sink = self.sink(directory)
            flow = gr.top_block()
            flow.connect(source, calibration, output)
            flow.connect(calibration, sink)
            flow.connect((calibration, 1), blocks.null_sink(gr.sizeof_float * 4))
            flow.connect((calibration, 2), blocks.null_sink(gr.sizeof_float * 4))
            flow.run()
            np.testing.assert_array_equal(np.array(output.data()).reshape(-1, 4), spectra)
            np.testing.assert_array_equal(self.read_spectra(directory), spectra)

    def test_weak_spectra_keep_their_digits(self):
        spectra = np.array([[1.234567e-6, 2e-5, 0, -3e-7], [1234.567, 1e9, .1, 1 / 3]], np.float32)
        with tempfile.TemporaryDirectory() as directory:
            self.sink(directory).work([spectra], [])
            np.testing.assert_allclose(self.read_spectra(directory), spectra, rtol=1e-6)

    def test_missing_folder_and_typed_text(self):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
            block = csv_filesink(4, 4e6, 1420e6, "~/horn data/day 1/", "True", 0, 1, "0", "90", "Morgantown")
            block.set_location("Morgantown/WV")
            block.set_az("N/A")
            block.set_elev("40")
            block.work([np.ones((1, 4), np.float32)], [])
            saved, = Path(home, "horn data", "day 1").iterdir()
            self.assertTrue(saved.name.endswith("_Morgantown-WV_N-A_40_spectrum.csv"), saved.name)


    def test_flowgraph_goes_on_if_a_file_cannot_be_written(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory, "folder")
            folder.write_text("a file, so nothing can be saved in it")
            block = self.sink(folder)
            self.assertEqual(block.work([np.ones((2, 4), np.float32)], []), 2)
            folder.unlink()
            block.work([np.ones((1, 4), np.float32)], [])
            self.assertEqual(len(self.read_spectra(folder)), 1)

    def test_new_frequency_and_sample_rate(self):
        with tempfile.TemporaryDirectory() as directory:
            block = self.sink(directory)
            block.set_freq(100e6)
            block.set_samp_rate(8e6)
            block.work([np.ones((1, 4), np.float32)], [])
            saved, = Path(directory).glob("*.csv")
            np.testing.assert_allclose(np.loadtxt(saved, delimiter=",")[:, 0], [96, 98, 100, 102])


if __name__ == '__main__':
    gr_unittest.run(qa_csv_filesink)
