#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import numpy as np
from gnuradio import gr_unittest, radio_astro

from qa_helpers import pulse_trains, run_streams


class qa_pulse_snr(gr_unittest.TestCase):

    def test_numbers_of_the_2019_block(self):
        ratio = run_streams(radio_astro.pulse_snr(200, 20, 1.5), *pulse_trains([0, 4, 10, 12]))
        np.testing.assert_allclose(ratio.ravel(), [1.12290740, 7.50169468, 19.9887924, 19.8186512], rtol=1e-4)

    def test_no_peak(self):
        _, noise = pulse_trains([0])
        self.assertEqual(run_streams(radio_astro.pulse_snr(200, 20, 1.5), np.zeros_like(noise), noise), 0.)

    def test_vectors_in_a_call(self):
        signal, noise = pulse_trains([0, 4, 10, 12, 1, 7])
        ratio = np.zeros(6, np.float32)
        self.assertEqual(radio_astro.pulse_snr(200, 20, 1.5).work([signal, noise], [ratio]), 6)
        single = run_streams(radio_astro.pulse_snr(200, 20, 1.5), signal, noise, calls=1)
        np.testing.assert_array_equal(single.ravel(), ratio)

    def test_filter_settings(self):
        for width, sigma in ((1, 2.), (25, 0.)):
            with self.assertRaisesRegex(ValueError, "width"):
                radio_astro.pulse_snr(200, width, sigma)


if __name__ == '__main__':
    gr_unittest.run(qa_pulse_snr)
