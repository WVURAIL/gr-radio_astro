#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import contextlib
import io

import numpy as np
from gnuradio import gr_unittest, radio_astro

from qa_helpers import pulse_trains, run_streams


class qa_spectral_detection(gr_unittest.TestCase):

    def search(self, signal, noise, calls=None, **settings):
        """Return the output and the printed lines for four DMs."""
        block = radio_astro.spectral_detection(200, 4, 20, **settings)
        with contextlib.redirect_stdout(io.StringIO()) as text:
            output = run_streams(block, signal, noise, calls=calls)
        return output, text.getvalue().splitlines()

    def test_numbers_of_the_2019_block(self):
        for heights, expected in (([40, 30, 25, 0], [158.882198, 131.315927, 110.991002, -3.66449524]),
                                  ([0, 30, 25, 0], [-3.49028463, 131.315927, 110.991002, -3.66449524])):
            ratio = radio_astro.spectral_detection(200, 4, 20).ratios(*pulse_trains(heights))
            np.testing.assert_allclose(ratio, expected, rtol=1e-4)

    def test_best_dm_is_sent_on(self):
        signal, noise = pulse_trains([0, 30, 25, 0])
        output, text = self.search(signal, noise)
        np.testing.assert_array_equal(output, signal[1:2])
        self.assertEqual(text, ["PULSAR DETECTED"])

    def test_nothing_found(self):
        for heights, settings in (([0, 0, 0, 0], {}), ([0, 30, 25, 0], {"threshold": 140.})):
            output, text = self.search(*pulse_trains(heights), **settings)
            np.testing.assert_array_equal(output, np.zeros((1, 200)))
            self.assertEqual(text, ["NO PULSAR DETECTED"])

    def test_frames_in_a_call(self):
        signal, noise = pulse_trains([0, 30, 25, 0, 0, 0, 0, 0, 40, 30, 25, 0])
        single, _ = self.search(signal, noise, calls=1)
        output = np.empty((3, 200), np.float32)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(radio_astro.spectral_detection(200, 4, 20).work([signal, noise], [output]), 3)
        np.testing.assert_array_equal(output, single)
        self.assertEqual(output.any(axis=1).tolist(), [True, False, True])


if __name__ == '__main__':
    gr_unittest.run(qa_spectral_detection)
