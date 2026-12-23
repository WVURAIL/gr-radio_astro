#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import glob
import time

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.rail import ascii_sink, radioastronomy

from qa_helpers import BANDWIDTH, FREQUENCY, VLEN, RunInScratchFolder, read_file


class qa_ascii_sink(RunInScratchFolder):

    def make_sink(self, nave, elevation=45.):
        return ascii_sink("Test.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., elevation,
                          radioastronomy.INTRECORD, radioastronomy.OBSSURVEY, 4, nave,
                          "telescope", "device", 21., 12., 13.)

    def test_saved_average_uses_each_spectrum_once(self):
        # whatever number of spectra GNU Radio passes to the block at a time
        data = np.array([np.full(VLEN, 2. ** i) for i in range(8)], dtype=np.float32)
        flowgraph = gr.top_block()
        sink, left = self.make_sink(8), blocks.vector_sink_f()
        flowgraph.connect(blocks.vector_source_f(data.ravel().tolist(), False, VLEN), sink, left)
        flowgraph.run()
        self.assertEqual(len(left.data()), len(data))
        files = glob.glob("../data/*.ast")
        self.assertEqual(len(files), 1)
        saved = read_file(files[0])
        np.testing.assert_allclose(saved.ydataA[:VLEN], data.sum(axis=0), rtol=1e-5)
        self.assertEqual((saved.bandwidthHz, saved.centerFreqHz, saved.nave), (BANDWIDTH, FREQUENCY, 8))
        self.assertEqual(saved.gains[:3], [21., 12., 13.])

    def test_new_average_length_starts_a_new_average(self):
        sink = self.make_sink(8)
        sink.work([np.full((3, VLEN), 5., np.float32)], [np.zeros(3, np.float32)])
        sink.set_nave(2)
        for _ in range(2):
            sink.work([np.ones((1, VLEN), np.float32)], [np.zeros(1, np.float32)])
            time.sleep(.001)    # an average that ends too early is not saved
        saved = read_file(glob.glob("../data/*.ast")[0])
        np.testing.assert_allclose(saved.ydataA[:VLEN], 2.)
        self.assertEqual(saved.nave, 2)

    def test_ground_spectra_are_saved_as_hot(self):
        sink = self.make_sink(2, elevation=-90.)
        sink.work([np.ones((2, VLEN), np.float32)], [np.zeros(2, np.float32)])
        self.assertEqual(len(glob.glob("../data/*.hot")), 1)


if __name__ == '__main__':
    gr_unittest.run(qa_ascii_sink)
