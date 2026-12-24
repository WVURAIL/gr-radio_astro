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


class qa_pulse_detection(gr_unittest.TestCase):

    def search(self, signal, noise, calls=None, **settings):
        """Return the output and the printed lines for four DMs."""
        block = radio_astro.pulse_detection(200, 4, 20, 1.5, **settings)
        with contextlib.redirect_stdout(io.StringIO()) as text:
            output = run_streams(block, signal, noise, calls=calls)
        return output, text.getvalue().splitlines()

    def test_best_dm_is_sent_on(self):
        # The signal-to-noise ratios are 1.1, 7.5, 19.99 and 19.8; see qa_pulse_snr.
        signal, noise = pulse_trains([0, 4, 10, 12])
        output, text = self.search(signal, noise)
        np.testing.assert_array_equal(output, signal[2:3])
        self.assertEqual(text, ["PULSAR DETECTED"])

    def test_two_dms_must_be_above_the_threshold(self):
        signal, noise = pulse_trains([0, 4, 10, 12])
        output, text = self.search(signal[[0, 1, 0, 3]], noise[[0, 1, 0, 3]])
        np.testing.assert_array_equal(output, np.zeros((1, 200)))
        self.assertEqual(text, ["NO PULSAR DETECTED"])
        output, _ = self.search(signal[[0, 1, 0, 3]], noise[[0, 1, 0, 3]], threshold=7.)
        np.testing.assert_array_equal(output, signal[3:4])
        with self.assertRaisesRegex(ValueError, "2 or more"):
            radio_astro.pulse_detection(n_dms=1)

    def test_noise_that_never_changes(self):
        signal, noise = pulse_trains([10, 10, 10, 10])
        for level in (0., 3.):
            output, text = self.search(signal, np.full_like(noise, level))
            np.testing.assert_array_equal(output, np.zeros((1, 200)))
            self.assertEqual(text, ["NO PULSAR DETECTED"])

    def test_frames_in_a_call(self):
        signal, noise = pulse_trains([0, 4, 10, 12, 0, 1, 2, 1, 10, 0, 11, 1])
        single, text = self.search(signal, noise, calls=1)
        output = np.empty((3, 200), np.float32)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(radio_astro.pulse_detection(200, 4, 20, 1.5).work([signal, noise], [output]), 3)
        np.testing.assert_array_equal(output, single)
        self.assertEqual(text, ["PULSAR DETECTED", "NO PULSAR DETECTED", "PULSAR DETECTED"])


if __name__ == '__main__':
    gr_unittest.run(qa_pulse_detection)
