#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

from pathlib import Path
import tempfile

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import png_print_spectrum

try:
    from matplotlib.figure import Figure
except ImportError:
    Figure = None


class qa_png_print_spectrum(gr_unittest.TestCase):

    def setUp(self):
        if Figure is None:
            self.skipTest("Matplotlib is not installed")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def printer(self, toggle="False", freq=1420.4e6):
        """Return a block that keeps the figures it makes in self.figures."""
        block = png_print_spectrum(64, 4e6, freq, str(self.folder / "horn_"), toggle, "_sky")
        self.figures = []

        def figure(*args, **kwargs):
            self.figures.append(Figure(*args, **kwargs))
            return self.figures[-1]
        block.Figure = figure
        return block

    def files(self):
        return list(self.folder.glob("*.png"))

    def test_one_plot_for_each_press_in_flowgraph(self):
        block = self.printer("True")
        tb = gr.top_block()
        tb.connect(blocks.vector_source_f(list(range(64 * 5)), False, 64), block)
        tb.run()
        saved, = self.files()
        self.assertRegex(saved.name, r"^horn_spectrum\d{4}-\d\d-\d\d_.*_sky\.png$")
        self.assertEqual(saved.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_button(self):
        block = self.printer()
        spectra = np.arange(192, dtype=np.float32).reshape(3, 64)
        block.work([spectra], [])
        self.assertEqual(self.files(), [])
        block.set_graphprint_toggle("True")
        self.assertEqual(block.work([spectra[1:]], []), 2)
        block.set_graphprint_toggle("False")    # the button is released
        block.work([spectra], [])
        self.assertEqual(len(self.files()), 1)
        frequencies, signal = self.figures[0].axes[0].lines[0].get_data()
        np.testing.assert_allclose(frequencies, 1418.4 + np.arange(64) / 16)
        np.testing.assert_array_equal(signal, spectra[1])

    def test_band_of_the_plot(self):
        for freq, band in ((1420.4e6, (1419.5, 1421.5)), (100e6, (98, 98 + 63 / 16))):
            block = self.printer("True", freq)
            block.work([np.ones((1, 64), np.float32)], [])
            np.testing.assert_allclose(self.figures[0].axes[0].get_xlim(), band)


    def test_flowgraph_goes_on_if_a_plot_cannot_be_saved(self):
        block = self.printer("True")
        block.prefix = str(self.folder / "file" / "horn_")
        (self.folder / "file").write_text("a file, so nothing can be saved in it")
        self.assertEqual(block.work([np.ones((2, 64), np.float32)], []), 2)

    def test_new_frequency_and_sample_rate(self):
        block = self.printer("True")
        block.set_freq(100e6)
        block.set_samp_rate(8e6)
        block.work([np.ones((1, 64), np.float32)], [])
        np.testing.assert_allclose(self.figures[0].axes[0].lines[0].get_xdata(), 96 + np.arange(64) / 8)


if __name__ == '__main__':
    gr_unittest.run(qa_png_print_spectrum)
