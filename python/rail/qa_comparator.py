#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.rail import comparator


class qa_comparator(gr_unittest.TestCase):

    def test_every_sample_is_compared(self):
        samples = [0, 5, 5.5, -9, 6, 5, 100, 4] * 50
        block = comparator(5)
        sink = blocks.vector_sink_i()
        tb = gr.top_block()
        tb.connect(blocks.vector_source_f(samples), block, sink)
        tb.run()
        self.assertEqual(list(sink.data()), [int(sample > 5) for sample in samples])

    def test_not_a_number_is_not_above_the_level(self):
        output = np.full(2, 7, dtype=np.int32)
        comparator().work([np.array([np.nan, np.inf], dtype=np.float32)], [output])
        self.assertEqual(output.tolist(), [0, 1])


if __name__ == '__main__':
    gr_unittest.run(qa_comparator)
