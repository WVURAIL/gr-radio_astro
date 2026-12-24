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
from gnuradio.radio_astro import vector_moving_average


class qa_vector_moving_average(gr_unittest.TestCase):

    def test_average_handles_a_batch_and_resets(self):
        block = vector_moving_average(float, 2, 2, False)
        data = np.array([[2, 4], [4, 8], [8, 16]], dtype=np.float32)
        output = np.zeros_like(data)
        self.assertEqual(block.work([data], [output]), 3)
        np.testing.assert_allclose(output, [[2, 4], [3, 6], [6, 12]])
        block.set_reset_integration(True)
        block.work([data[:1]], [output[:1]])
        np.testing.assert_allclose(output[0], data[0])

    def test_types_in_flowgraph(self):
        for intype, letter in ((complex, "c"), (float, "f"), (int, "i")):
            data = 6 * np.arange(1, 11)
            block = vector_moving_average(intype, 1, 3, 0)
            sink = getattr(blocks, "vector_sink_" + letter)(1)
            tb = gr.top_block()
            tb.connect(getattr(blocks, "vector_source_" + letter)(data.tolist()), block, sink)
            tb.run()
            np.testing.assert_allclose(sink.data(), [data[max(0, i - 2):i + 1].mean() for i in range(10)])

    def test_unknown_type(self):
        with self.assertRaisesRegex(ValueError, "complex, float or int"):
            vector_moving_average(str, 2, 2, 0)

    def test_an_average_needs_a_vector(self):
        with self.assertRaisesRegex(ValueError, "averaging_length"):
            vector_moving_average(float, 2, 0, 0)


if __name__ == '__main__':
    gr_unittest.run(qa_vector_moving_average)
