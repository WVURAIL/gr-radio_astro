#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2020 Kevin Bandura.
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

import time

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import integration


class qa_integration(gr_unittest.TestCase):

    def average(self, block, spectra):
        """Send spectra through the block in a flowgraph and return the means."""
        spectra = np.asarray(spectra, dtype=np.float32)
        channels = spectra.shape[1]
        source = blocks.vector_source_f(spectra.ravel().tolist(), False, channels)
        sink = blocks.vector_sink_f(channels)
        tb = gr.top_block()
        tb.connect(source, block, sink)
        tb.run()
        return np.reshape(sink.data(), (-1, channels))

    def call(self, block, spectra, room):
        """Call the block once with room for some means; return the number of spectra used and the means."""
        used = []
        block.consume = lambda port, count: used.append(count)
        output = np.full((room, block.vec_length), -999, dtype=np.float32)
        produced = block.general_work([np.asarray(spectra, dtype=np.float32)], [output])
        np.testing.assert_array_equal(output[produced:], -999)
        return used[0], output[:produced].tolist()

    def test_exact_window_and_batch(self):
        for inputs, expected in [([[1, 2], [3, 4]], [[2, 3]]),
                                 ([[1, 2], [3, 4], [5, 6], [7, 8]], [[2, 3], [6, 7]])]:
            self.assertEqual(self.call(integration(2, 2), inputs, len(expected)), (len(inputs), expected))
            np.testing.assert_array_equal(self.average(integration(2, 2), inputs), expected)

    def test_output_capacity_limits_consumption(self):
        block = integration(2, 2)
        spectra = [[1, 2], [3, 4], [5, 6], [7, 8]]
        self.assertEqual(self.call(block, spectra, 1), (2, [[2, 3]]))
        self.assertEqual(self.call(block, spectra[2:], 1), (2, [[6, 7]]))

    def test_incomplete_window_is_kept(self):
        block = integration(2, 2)
        spectra = [[1, 2], [3, 4], [5, 6], [7, 8]]
        self.assertEqual(self.call(block, spectra[:3], 2), (3, [[2, 3]]))
        self.assertEqual(self.call(block, spectra[3:], 1), (1, [[6, 7]]))
        # The spectra of an incomplete window at the end give no output.
        np.testing.assert_array_equal(self.average(integration(2, 2), spectra[:3]), [[2, 3]])

    def test_changed_decimation_in_flowgraph(self):
        block = integration(2, 2)
        block.set_n_integrations(3)
        np.testing.assert_array_equal(self.average(block, np.arange(1, 13).reshape(6, 2)), [[3, 4], [9, 10]])

    def test_smaller_number_in_the_middle_of_a_window(self):
        block = integration(1, 5)
        self.assertEqual(self.call(block, [[1], [2], [3]], 1), (3, []))
        block.set_n_integrations(2)
        self.assertEqual(self.call(block, [[10], [20]], 4), (2, [[2], [15]]))

    def test_window_larger_than_the_buffer(self):
        # The number can become larger than what the buffers of a running flowgraph can hold.
        source = blocks.null_source(gr.sizeof_float * 4096)
        block = integration(4096, 2)
        sink = blocks.vector_sink_f(4096)
        tb = gr.top_block()
        tb.connect(source, blocks.head(gr.sizeof_float * 4096, 5000), blocks.throttle(gr.sizeof_float * 4096, 20000),
                   block, sink)
        tb.start()
        time.sleep(.05)
        block.set_n_integrations(1000)
        before = len(sink.data()) // 4096
        tb.wait()
        self.assertGreaterEqual(len(sink.data()) // 4096 - before, 2)

    def test_spectrometer_window_in_flowgraph(self):
        # Defaults in examples/dspira/spectrometry/calibrated-spectrometer.grc.
        channels = 4096
        n = int(0.4 * 10e6 / channels / 16)
        spectra = np.arange(3 * n * channels, dtype=np.float32).reshape(-1, channels)
        # Linear ramp, so the center spectrum equals the mean of each window.
        np.testing.assert_array_equal(self.average(integration(channels, n), spectra), spectra[n // 2::n])

    def test_decimal_number_from_a_slider(self):
        block = integration(1, 2.0)
        block.set_n_integrations(11.0)
        self.assertEqual(block.n_integrations, 11)
        spectra = np.arange(22).reshape(-1, 1)
        np.testing.assert_array_equal(self.average(block, spectra), [[5], [16]])

    def test_invalid_integration_count(self):
        with self.assertRaises(ValueError):
            integration(2, 0)
        block = integration(2, 2)
        with self.assertRaises(ValueError):
            block.set_n_integrations(-1)
        self.assertEqual(block.n_integrations, 2)


if __name__ == '__main__':
    gr_unittest.run(qa_integration)
