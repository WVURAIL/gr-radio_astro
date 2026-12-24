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

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import power_spectrum


class qa_power_spectrum(gr_unittest.TestCase):

    def test_known_spectrum(self):
        block = power_spectrum(4)
        data = np.array([[1, 0, -1, 0]], dtype=np.complex64)
        output = np.zeros_like(data)
        self.assertEqual(block.work([data], [output]), 1)
        np.testing.assert_allclose(output, [[0, 4, 0, 4]])

    def test_every_vector_has_its_own_spectrum(self):
        samples = np.exp(2j * np.pi * np.outer(np.arange(20) % 8, np.arange(8)) / 8) * np.arange(1, 21)[:, None]
        block = power_spectrum(8)
        sink = blocks.vector_sink_c(8)
        tb = gr.top_block()
        tb.connect(blocks.vector_source_c(samples.ravel().tolist(), False, 8), block, sink)
        tb.run()
        expected = np.zeros((20, 8))
        expected[np.arange(20), np.arange(20) % 8] = (8 * np.arange(1, 21)) ** 2
        np.testing.assert_allclose(np.reshape(sink.data(), (20, 8)), expected, atol=.01)

    def test_vector_of_one_sample(self):
        block = power_spectrum(1)
        sink = blocks.vector_sink_c(1)
        tb = gr.top_block()
        tb.connect(blocks.vector_source_c([1, 2j, 3]), block, sink)
        tb.run()
        np.testing.assert_allclose(sink.data(), [1, 4, 9])


if __name__ == '__main__':
    gr_unittest.run(qa_power_spectrum)
