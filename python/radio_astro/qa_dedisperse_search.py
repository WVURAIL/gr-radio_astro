#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import numpy as np
from gnuradio import gr_unittest, radio_astro

from qa_helpers import run_streams


class qa_dedisperse_search(gr_unittest.TestCase):

    def test_known_shifts(self):
        frame = np.array([[0, 10, 0, 20, 0, 30]], np.float32)
        block = radio_astro.dedisperse_search(2, [0, 1, 8], 1000., 200., 1., 3)
        np.testing.assert_array_equal(run_streams(block, frame), [[10, 20, 30], [30, 10, 20], [20, 30, 10]])

    def test_numbers_of_the_2019_block(self):
        frames = (np.arange(64)**2 % 23).reshape(2, 32).astype(np.float32)
        block = radio_astro.dedisperse_search(4, [0, 10, 20, 30], 1400., 100., 1., 8)
        np.testing.assert_array_equal(run_streams(block, frames), [
            [14, 34, 44, 44, 34, 14, 30, 36], [38, 38, 33, 34, 25, 52, 23, 7],
            [23, 54, 22, 28, 46, 34, 29, 14], [19, 37, 38, 33, 18, 37, 45, 23],
            [32, 41, 40, 6, 31, 46, 28, 46], [44, 32, 37, 27, 30, 23, 29, 48],
            [37, 34, 36, 30, 37, 36, 20, 40], [21, 51, 40, 24, 21, 28, 48, 37]])

    def test_same_as_dedispersion_for_each_dm(self):
        dms = [0., 12.5, 40., 95.]
        frames = np.random.default_rng(1).integers(0, 100, (6, 64 * 32)).astype(np.float32)
        output = run_streams(radio_astro.dedisperse_search(32, dms, 1400., 100., 1., 64), frames)
        for i, dm in enumerate(dms):
            one = run_streams(radio_astro.dedispersion(32, dm, 1400., 100., 1., 64), frames)
            np.testing.assert_array_equal(output[i::len(dms)], one)

    def test_pulse_is_highest_at_its_dm(self):
        nt, channels, dms = 128, 16, [0., 20., 40., 60.]
        block = radio_astro.dedisperse_search(channels, dms, 1400., 100., 1., nt)
        frame = np.zeros((nt, channels), np.float32)
        frame[(90 - block.shifts[2]) % nt, np.arange(channels)] = 1.
        output = run_streams(block, frame.reshape(1, -1))
        self.assertEqual(np.unravel_index(output.argmax(), output.shape), (2, 90))
        self.assertEqual(output.max(), channels)

    def test_frames_in_a_call(self):
        frames = np.random.default_rng(1).normal(10., 1., (5, 32)).astype(np.float32)
        single = run_streams(radio_astro.dedisperse_search(4, [0, 10, 20], 1400., 100., 1., 8), frames, calls=3)
        block = radio_astro.dedisperse_search(4, [0, 10, 20], 1400., 100., 1., 8)
        output = np.zeros((15, 8), np.float32)
        self.assertEqual(block.work([frames], [output]), 15)
        np.testing.assert_array_equal(output, single)

    def test_list_of_dms(self):
        frame = np.ones((1, 32), np.float32)
        for dms in (20, [20], (20,), np.array([20.])):
            self.assertEqual(run_streams(radio_astro.dedisperse_search(4, dms, nt=8), frame).shape, (1, 8))
        with self.assertRaisesRegex(ValueError, "at least one"):
            radio_astro.dedisperse_search(4, [], nt=8)


if __name__ == '__main__':
    gr_unittest.run(qa_dedisperse_search)
