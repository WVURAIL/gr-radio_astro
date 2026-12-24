#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import numpy as np
from gnuradio import gr_unittest
from gnuradio.radio_astro import vmedian

from qa_helpers import VLEN, run_vectors


def trimmed_mean(data, n):
    """Average of each group of n vectors without its lowest and highest values."""
    groups = data[:len(data) // n * n].reshape(-1, n, data.shape[1])
    return (groups.sum(axis=1) - groups.min(axis=1) - groups.max(axis=1)) / (n - 2)


class qa_vmedian(gr_unittest.TestCase):

    def setUp(self):
        self.data = np.random.default_rng(1).normal(10., 1., (48, VLEN)).astype(np.float32)

    def test_medians_drop_the_extremes(self):
        self.data = np.random.default_rng(1).normal(10., 1., (120, VLEN)).astype(np.float32)
        for n in range(3, 41):
            with self.subTest(n=n):
                output, _ = run_vectors(vmedian(VLEN, n), self.data)
                np.testing.assert_allclose(output, trimmed_mean(self.data, n), rtol=1e-5)

    def test_fewer_than_three_vectors_count_as_three(self):
        for n in (-1, 0, 1, 2):
            with self.subTest(n=n):
                output, _ = run_vectors(vmedian(VLEN, n), self.data)
                np.testing.assert_allclose(output, trimmed_mean(self.data, 3), rtol=1e-5)

    def test_median_of_long_vectors(self):
        for length in (4096, 16384):
            with self.subTest(length=length):
                data = np.random.default_rng(4).normal(10., 1., (8, length)).astype(np.float32)
                output, _ = run_vectors(vmedian(length, 4), data)
                np.testing.assert_allclose(output, trimmed_mean(data, 4), rtol=1e-5)

    def test_unsupported_lengths_are_refused(self):
        for length in (16, 32768):
            with self.assertRaises(ValueError):
                vmedian(length, 4)

    def test_median_of_a_new_number_of_vectors(self):
        block = vmedian(VLEN, 6)
        run_vectors(block, np.ones((4, VLEN), np.float32))    # an unfinished group
        block.set_mode(4)
        output, _ = run_vectors(block, np.ones((8, VLEN), np.float32))
        np.testing.assert_array_equal(output, np.ones((2, VLEN)))

    def test_median_removes_a_spike(self):
        self.data[1, 5] = 1.e4
        output, _ = run_vectors(vmedian(VLEN, 4), self.data)
        self.assertLess(output[0, 5], 20.)

    def test_a_strong_spike_does_not_change_the_median(self):
        for position in range(4):
            data = np.repeat(np.float32([1., 2., 3., 4.]), VLEN).reshape(4, VLEN)
            data[position] = 1.e8
            output, _ = run_vectors(vmedian(VLEN, 4), data)
            np.testing.assert_allclose(output[0], np.median(data[:, 0]), rtol=1e-6)


if __name__ == '__main__':
    gr_unittest.run(qa_vmedian)
