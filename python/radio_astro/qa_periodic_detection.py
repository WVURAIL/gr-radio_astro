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


class qa_periodic_detection(gr_unittest.TestCase):
    """The pulses come every 20 ms, so the harmonics are at every tenth sample of the transform."""

    def search(self, signal, noise, calls=None, **settings):
        """Return the output and the printed lines for four DMs."""
        block = radio_astro.periodic_detection(200, 4, 50., 1., **settings)
        with contextlib.redirect_stdout(io.StringIO()) as text:
            output = run_streams(block, signal, noise, calls=calls)
        return output, text.getvalue().splitlines()

    def test_numbers_of_the_2019_block(self):
        output, text = self.search(*pulse_trains([0, 4, 10, 12]))
        self.assertEqual(text, ["PULSAR DETECTED"])
        np.testing.assert_allclose(output[0, [0, 1, 10, 20, 190]],
                                   [0., 17.4543171, 396.886780, 274.947723, 396.886780], rtol=1e-4, atol=1e-4)

    def test_threshold(self):
        # The highest signal-to-noise ratio in these is 94.0, or 40.6 without the first harmonic.
        trains = pulse_trains([0, 4, 10, 12])
        for settings, found in (({"threshold": 93.}, True), ({"threshold": 95.}, False),
                                ({"threshold": 40., "first": 1}, True), ({"threshold": 41., "first": 1}, False)):
            with self.subTest(settings):
                output, text = self.search(*trains, **settings)
                self.assertEqual(output.any(), found)
                self.assertEqual(text, ["PULSAR DETECTED" if found else "NO PULSAR DETECTED"])

    def test_noise(self):
        output, text = self.search(*pulse_trains([0, 0, 0, 0]))
        np.testing.assert_array_equal(output, np.zeros((1, 200)))
        self.assertEqual(text, ["NO PULSAR DETECTED"])

    def test_noise_that_never_changes(self):
        signal, noise = pulse_trains([10, 10, 10, 10])
        for level in (0., 3.):
            output, text = self.search(signal, np.full_like(noise, level))
            np.testing.assert_array_equal(output, np.zeros((1, 200)))
            self.assertEqual(text, ["NO PULSAR DETECTED"])

    def test_frames_in_a_call(self):
        signal, noise = pulse_trains([0, 4, 10, 12, 0, 0, 0, 0, 10, 0, 11, 1])
        single, _ = self.search(signal, noise, calls=1)
        output = np.empty((3, 200), np.float32)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(radio_astro.periodic_detection(200, 4, 50., 1.).work([signal, noise], [output]), 3)
        np.testing.assert_array_equal(output, single)
        self.assertEqual(output.any(axis=1).tolist(), [True, False, True])

    def test_sections_that_do_not_fit(self):
        with self.assertRaisesRegex(ValueError, "past the end"):
            radio_astro.periodic_detection(200, 4, 50., 1., harmonics=20)
        with self.assertRaisesRegex(ValueError, "longer than one pulse period"):
            radio_astro.periodic_detection(200, 4, 1., 1.)


if __name__ == '__main__':
    gr_unittest.run(qa_periodic_detection)
