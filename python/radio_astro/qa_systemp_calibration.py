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
import tempfile

import numpy as np
from gnuradio import gr_unittest
from gnuradio.radio_astro import systemp_calibration


class qa_systemp_calibration(gr_unittest.TestCase):

    def calibration(self, prefix="", length=4096, clip="False", freq=1419e6):
        return systemp_calibration(length, "hot", 10e6, freq, prefix, False, clip, "180", "40", "test")

    def run_calibration(self, block, spectra, capacity=None):
        count = len(spectra) if capacity is None else capacity
        outputs = [np.full((count, block.vec_length), np.nan, np.float32) for _ in range(3)]
        consumed = block.work([spectra], outputs)
        self.assertEqual(consumed, min(len(spectra), count))
        return [output[:consumed].copy() for output in outputs]

    def test_calibration_references_and_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            block = self.calibration(str(Path(directory) / "spectrum_"))

            def sample(mode, value):
                block.set_collect(mode)
                return self.run_calibration(block, np.full((1, 4096), value, np.float32))[0][0]

            sample("hot", 350)
            hot = block.hot.copy()
            sample("cold", 60)
            np.testing.assert_array_equal(block.hot, hot)
            cold = block.cold.copy()
            np.testing.assert_allclose(sample("cal", 60), 10, atol=1e-5)
            block.set_spectrumcapture_toggle(True)
            np.testing.assert_allclose(sample("cal", 80), 30, atol=1e-5)
            np.testing.assert_array_equal(block.hot, hot)
            np.testing.assert_array_equal(block.cold, cold)
            saved = list(Path(directory).glob("*.csv"))
            self.assertEqual(len(saved), 1)
            data = np.loadtxt(saved[0], delimiter=",")
            self.assertEqual(data.shape, (4096, 2))
            np.testing.assert_allclose(data[:, 1], 30, atol=1e-4)

    def test_all_modes_match_separate_scheduler_calls(self):
        batched, separate = self.calibration(), self.calibration()
        shape = np.linspace(0.95, 1.05, 4096, dtype=np.float32)
        for mode, values in [("hot", [340, 350, 360]), ("cold", [50, 60, 70]),
                             ("cal", [75, 85, 95]), ("nocal", [10, 20, 30]),
                             ("nocal_nofilter", [1, 2, 3])]:
            with self.subTest(mode=mode):
                batched.set_collect(mode)
                separate.set_collect(mode)
                spectra = np.array([shape * value for value in values], np.float32)
                actual = self.run_calibration(batched, spectra)
                expected = [self.run_calibration(separate, row[None, :]) for row in spectra]
                for port in range(3):
                    np.testing.assert_allclose(actual[port], np.concatenate([x[port] for x in expected]))
                np.testing.assert_array_equal(batched.hot, separate.hot)
                np.testing.assert_array_equal(batched.cold, separate.cold)

    def test_partial_capacity_and_empty_input(self):
        block = self.calibration(length=4)
        block.set_collect("nocal_nofilter")
        spectra = np.arange(12, dtype=np.float32).reshape(3, 4)
        actual = self.run_calibration(block, spectra, capacity=2)
        np.testing.assert_array_equal(actual[0], spectra[:2])
        self.run_calibration(block, spectra[:0])

    def test_one_capture_per_request_uses_first_available_spectrum(self):
        with tempfile.TemporaryDirectory() as directory:
            block = self.calibration(str(Path(directory) / "capture_"), length=4)
            block.set_collect("nocal_nofilter")
            spectra = np.arange(12, dtype=np.float32).reshape(3, 4)
            block.set_spectrumcapture_toggle(True)
            self.run_calibration(block, spectra[:0])
            self.assertTrue(block.spectrumcapture_toggle)
            self.run_calibration(block, spectra)
            self.run_calibration(block, spectra)
            files = list(Path(directory).glob("*.csv"))
            self.assertEqual(len(files), 1)
            np.testing.assert_allclose(np.loadtxt(files[0], delimiter=",")[:, 1], spectra[0])
            np.testing.assert_array_equal(block.spectrum, spectra[-1])

    def test_button_saves_once_when_it_is_pressed(self):
        with tempfile.TemporaryDirectory() as directory:
            block = self.calibration(str(Path(directory) / "capture_"), length=4)
            for value in ("True", "False"):
                block.set_spectrumcapture_toggle(value)
                self.run_calibration(block, np.ones((1, 4), np.float32))
            self.assertEqual(len(list(Path(directory).glob("*.csv"))), 1)

    def test_other_vector_lengths_and_frequencies(self):
        for length, freq in ((4, 1419e6), (64, 1419e6), (1024, 1419e6), (8192, 1420.4e6), (1024, 100e6)):
            with self.subTest(length=length, freq=freq):
                block = self.calibration(length=length, freq=freq)
                block.set_collect("nocal")
                spectrum = np.full((1, length), 10, np.float32)
                middle = slice(length // 4, length - length // 4)
                if length >= 64:
                    spectrum[0, length // 2] = 1000     # a noise spike
                    np.testing.assert_allclose(self.run_calibration(block, spectrum)[0][0][middle], 10, rtol=1e-3)
                self.run_calibration(block, spectrum)

    def test_smoothing_keeps_a_straight_line_except_near_the_edges(self):
        block = self.calibration(length=1024)
        line = np.linspace(100, 101, 1024, dtype=np.float32)
        for mode, reach in (("nocal", 8), ("hot", 50)):
            block.set_collect(mode)
            result = self.run_calibration(block, line[None, :])[0][0]
            np.testing.assert_allclose(result[reach:-reach], line[reach:-reach], atol=1e-4)
            np.testing.assert_allclose(result, line, atol=0.05)

    def test_clipped_edges(self):
        for length, edge in ((4096, 410), (1024, 102), (512, 51)):
            block = self.calibration(length=length, clip="True")
            block.set_collect("nocal")
            spectrum = self.run_calibration(block, np.ones((1, length), np.float32))[0][0]
            np.testing.assert_array_equal(np.flatnonzero(spectrum), np.arange(edge, length - edge))


    def test_calibration_goes_on_if_a_file_cannot_be_written(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory, "folder")
            folder.write_text("a file, so nothing can be saved in it")
            block = self.calibration(str(folder / "capture_"), length=4)
            block.set_spectrumcapture_toggle("True")
            self.run_calibration(block, np.ones((2, 4), np.float32))
            folder.unlink()
            block.set_spectrumcapture_toggle("True")    # the next press tries again
            self.run_calibration(block, np.ones((1, 4), np.float32))
            self.assertEqual(len(list(folder.glob("*.csv"))), 1)

    def test_new_frequency_and_sample_rate(self):
        for block in (self.calibration(freq=1000e6), self.calibration(freq=1420.4e6)):
            block.set_freq(1419e6)
            block.set_samp_rate(5e6)
            new = systemp_calibration(4096, "hot", 5e6, 1419e6, "", False, "False", "180", "40", "test")
            np.testing.assert_array_equal(block.frequencies, new.frequencies)
            np.testing.assert_array_equal(block.threshold_channels, new.threshold_channels)


if __name__ == '__main__':
    gr_unittest.run(qa_systemp_calibration)
