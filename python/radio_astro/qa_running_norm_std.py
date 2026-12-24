#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2025 Kevin Bandura.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import running_norm_std


class qa_running_norm_std(gr_unittest.TestCase):

    def test_instance(self):
        # One vector of 1024 floats, keeping 8 of them for the running standard
        # deviation. intype is one of complex/float/int, as declared in
        # grc/radio_astro_running_norm_std.block.yml.
        instance = running_norm_std(float, 1024, 8)
        self.assertEqual(instance.vec_length, 1024)
        self.assertEqual(instance.running_length, 8)
        self.assertEqual(instance.data_history.shape, (8, 1024))

    def test_instance_rejects_unknown_type(self):
        # The constructor raises for anything that is not complex, float or int.
        with self.assertRaisesRegex(ValueError, "complex, float or int"):
            running_norm_std(str, 1024, 8)

    def test_a_standard_deviation_needs_a_vector(self):
        with self.assertRaisesRegex(ValueError, "running_length"):
            running_norm_std(float, 1024, 0)

    def test_latest_vectors_in_any_division(self):
        data = np.random.RandomState(1).normal(100, 5, (12, 3)).astype(np.float32)
        expected = [data[max(0, i - 3):i + 1].std(axis=0) for i in range(12)]
        for division in ([12], [1] * 12, [5, 1, 6]):
            block = running_norm_std(float, 3, 4)
            output = np.empty_like(data)
            start = 0
            for count in division:
                part = slice(start, start + count)
                self.assertEqual(block.work([data[part]], [output[part]]), count)
                start += count
            np.testing.assert_allclose(output, expected, atol=1e-4)

    def test_single_samples_in_flowgraph(self):
        # As in examples/lightning/standard-deviation.grc
        block = running_norm_std(float, 1, 2)
        sink = blocks.vector_sink_f()
        tb = gr.top_block()
        tb.connect(blocks.vector_source_f([5, 5, 5, 9, 9, 9]), block, sink)
        tb.run()
        np.testing.assert_allclose(sink.data(), [0, 0, 0, 2, 0, 0])


if __name__ == '__main__':
    gr_unittest.run(qa_running_norm_std)
