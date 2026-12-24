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

from pathlib import Path
import tempfile

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import chart_recorder


class qa_chart_recorder(gr_unittest.TestCase):

    def draw(self, block, samples):
        """Give the samples to the block in one call and return the charts."""
        samples = np.array(samples, dtype=np.float32)
        charts = np.empty((len(samples), block.scan_length), dtype=np.float32)
        self.assertEqual(block.work([samples], [charts]), len(samples))
        return charts

    def test_every_sample_is_drawn_on_its_own_chart(self):
        block = chart_recorder(3, 1, 0, "", 1.)
        np.testing.assert_array_equal(self.draw(block, [1, 2, 3, 4]),
                                      [[1, 0, 0], [1, 2, 0], [1, 2, 3], [4, 2, 3]])
        np.testing.assert_array_equal(self.draw(block, [5]), [[4, 5, 3]])

    def test_flowgraph(self):
        samples = list(range(1, 101))
        block = chart_recorder(4, 1, 0, "", 1.)
        sink = blocks.vector_sink_f(4)
        tb = gr.top_block()
        tb.connect(blocks.vector_source_f(samples), block, sink)
        tb.run()
        separate = chart_recorder(4, 1, 0, "", 1.)
        expected = np.concatenate([self.draw(separate, [sample]) for sample in samples])
        np.testing.assert_array_equal(np.reshape(sink.data(), (-1, 4)), expected)

    def test_hold_and_go_on(self):
        block = chart_recorder(3, 1, 0, "", 1.)
        self.draw(block, [1])
        block.start_run(0)
        np.testing.assert_array_equal(self.draw(block, [8, 9]), [[1, 0, 0], [1, 0, 0]])
        block.start_run(1)
        np.testing.assert_array_equal(self.draw(block, [2]), [[1, 2, 0]])

    def test_one_chart_is_saved_for_each_press(self):
        with tempfile.TemporaryDirectory() as directory:
            prefix = str(Path(directory) / "new folder" / "chart_")
            block = chart_recorder(5, 1, 0, prefix, .1)
            self.draw(block, [1, 2])
            block.save_file(1)
            self.draw(block, [3, 4])
            block.save_file(0)      # the button is released
            self.draw(block, [5])
            saved = list(Path(directory).glob("new folder/chart_*_continuum.csv"))
            self.assertEqual(len(saved), 1)
            # The chart as it was after the first sample that followed the press
            np.testing.assert_allclose(np.loadtxt(saved[0], delimiter=","),
                                       [[0, 1], [.1, 2], [.2, 3], [.3, 0], [.4, 0]])
            for _ in range(2):      # two presses within a second
                block.save_file(1)
                self.draw(block, [6])
            self.assertEqual(len(list(Path(directory).glob("new folder/*.csv"))), 3)


    def test_drawing_goes_on_if_a_chart_cannot_be_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory, "folder")
            folder.write_text("a file, so nothing can be saved in it")
            block = chart_recorder(3, 1, 1, str(folder / "chart_"), 1.)
            np.testing.assert_array_equal(self.draw(block, [1, 2]), [[1, 0, 0], [1, 2, 0]])
            folder.unlink()
            block.save_file(1)      # the next press tries again
            self.draw(block, [3])
            self.assertEqual(len(list(folder.glob("*.csv"))), 1)


if __name__ == '__main__':
    gr_unittest.run(qa_chart_recorder)
