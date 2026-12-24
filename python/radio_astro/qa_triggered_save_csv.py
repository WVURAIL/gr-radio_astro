#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import os
from pathlib import Path
import tempfile
from unittest.mock import patch

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import triggered_save_csv


class qa_triggered_save_csv(gr_unittest.TestCase):

    def setUp(self):
        # The block saves in the current folder.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)

    def recordings(self):
        """Return the recordings in the order of their dates, and remove the files."""
        files = sorted(Path().glob("*.csv"))
        data = [np.loadtxt(path, dtype=complex).reshape(-1, 2) for path in files]
        for path in files:
            path.unlink()
        return data

    def vectors(self, *numbers):
        """Return vectors that hold their number."""
        return np.array([[number, number * 1j] for number in numbers], dtype=np.complex64)

    def test_recording_starts_at_the_trigger_in_any_division(self):
        trigger = np.array([0, 0, 1, 0, 1, 0, 0, 1, 1, 1, 1, 0], dtype=np.int32)
        for division in ([12], [1] * 12, [3, 1, 5, 3], [2, 10]):
            block = triggered_save_csv(3, 2, "test")
            start = 0
            for count in division:
                part = slice(start, start + count)
                self.assertEqual(block.work([trigger[part], self.vectors(*range(12))[part]], []), count)
                start += count
            first, second = self.recordings()[:2]
            np.testing.assert_array_equal(first, self.vectors(2, 3, 4))     # the trigger at 4 is ignored
            np.testing.assert_array_equal(second, self.vectors(7, 8, 9))

    def test_a_recording_needs_a_vector(self):
        with self.assertRaisesRegex(ValueError, "save_length"):
            triggered_save_csv(0, 2, "test")

    def test_flowgraph(self):
        trigger = [0] * 100
        trigger[30] = trigger[70] = 1
        block = triggered_save_csv(20, 2, "horn/A")
        tb = gr.top_block()
        tb.connect(blocks.vector_source_i(trigger), (block, 0))
        tb.connect(blocks.vector_source_c(self.vectors(*range(100)).ravel().tolist(), False, 2), (block, 1))
        tb.run()
        self.assertEqual(len(list(Path().glob("*_horn-A_timestream.csv"))), 2)
        first, second = self.recordings()
        np.testing.assert_array_equal(first, self.vectors(*range(30, 50)))
        np.testing.assert_array_equal(second, self.vectors(*range(70, 90)))


    def test_flowgraph_goes_on_if_a_file_cannot_be_written(self):
        block = triggered_save_csv(1, 2, "test")
        with patch.object(np, "savetxt", side_effect=OSError(28, "No space left on device")):
            self.assertEqual(block.work([np.array([1], np.int32), self.vectors(1)], []), 1)
        self.assertEqual(block.work([np.array([1], np.int32), self.vectors(2)], []), 1)
        np.testing.assert_array_equal(np.loadtxt(block.textfilename, dtype=complex), self.vectors(2)[0])


if __name__ == '__main__':
    gr_unittest.run(qa_triggered_save_csv)
