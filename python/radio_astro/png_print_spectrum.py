#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2021 gr-radio_astro author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


from datetime import datetime
import os

import numpy as np
from gnuradio import gr
from ._spectrum_file import channel_frequencies, create_file

class png_print_spectrum(gr.sync_block):
    """
    Save a plot of a spectrum as a PNG picture on request.

    The plot shows the band around the hydrogen line, 1419.5 to 1421.5 MHz, or
    the whole spectrum if it does not reach that band. The file name is
    prefix + "spectrum" + date and time + graphinfo + ".png".

    Args:
        vec_length: number of channels in a spectrum
        samp_rate: sample rate, which is the width of the spectrum, in Hz
        freq: center frequency in Hz
        prefix: folder and start of the file name
        graphprint_toggle: the text "True" to save one plot
        graphinfo: text for the file name
    """

    def __init__(self, vec_length, samp_rate, freq, prefix, graphprint_toggle, graphinfo):
        gr.sync_block.__init__(self,
            name="png_print_spectrum",
            in_sig=[(np.float32, int(vec_length))],
            out_sig=None)

        self.vec_length = int(vec_length)
        self.samp_rate = samp_rate
        self.freq = freq
        self.prefix = prefix
        self.graphprint_toggle = graphprint_toggle
        self.graphinfo = graphinfo
        self.frequencies = channel_frequencies(freq, samp_rate, self.vec_length)

        # Not pyplot, which chooses the display for every plot of the program.
        try:
            from matplotlib.figure import Figure
            self.Figure = Figure
        except ImportError:
            print("png_print_spectrum saves no plots without Matplotlib. On Ubuntu: sudo apt install python3-matplotlib")
            self.Figure = None

    def work(self, input_items, output_items):
        for spectrum in input_items[0]:
            if self.graphprint_toggle == "True":     #If true, write the spectrum to a .png file.
                self.graphprint_toggle = "False"
                if self.Figure:
                    self._save(spectrum)
        return len(input_items[0])

    def _save(self, spectrum):
        frequencies = self.frequencies/1e6
        font1 = {'family': 'serif', 'color': 'darkred', 'weight': 'bold', 'size': 20,}
        font2 = {'family': 'serif', 'color': 'darkblue', 'weight': 'bold', 'size': 28,}

        fig = self.Figure(figsize=(16, 12))
        ax = fig.subplots()
        ax.plot(frequencies, spectrum, linewidth=3)
        ax.set_title("Spectrum collected at " + datetime.now().strftime("%Y-%m-%d_%H.%M.%S"), fontdict=font2)
        ax.set_xlabel("Frequency (MHz)", fontdict=font1)
        ax.set_ylabel("Signal", fontdict=font1)

        if frequencies[0] < 1421.5 and frequencies[-1] > 1419.5:
            ax.set_xlim(1419.5, 1421.5)
            ax.set_xticks(np.arange(1419.5, 1421.55, 0.1))
            ax.axvline(x=1420.4058, linewidth=2, color='r')  # indicate unshifted HI peak position.
        else:
            ax.set_xlim(frequencies[0], frequencies[-1])
        ax.axhline(linewidth=2, color='black')

        # Add grid lines, with faint grey lines at the minor ticks
        ax.minorticks_on()
        ax.grid(True, which='major', color='#666666', linestyle='-', linewidth=1)
        ax.grid(True, which='minor', color='#999999', linestyle='-', alpha=0.2)

        try:
            with create_file(self.prefix + "spectrum", self.graphinfo + ".png", "xb") as stream:
                fig.suptitle(os.path.basename(stream.name), **font1)
                fig.savefig(stream, format="png")
        except OSError as problem:      # such as a full disk; the flowgraph goes on
            print("Plot not saved:", problem)

    def set_freq(self, freq):
        self.freq = freq
        self.frequencies = channel_frequencies(self.freq, self.samp_rate, self.vec_length)

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.frequencies = channel_frequencies(self.freq, self.samp_rate, self.vec_length)

    #Check if graphprint_toggle is changed:

    def set_graphprint_toggle(self, graphprint_toggle):
        # A push button sends "True" when it is pressed and "False" when it is released.
        if graphprint_toggle == "True":
            self.graphprint_toggle = "True"

    def set_graphinfo(self, graphinfo):
        self.graphinfo = graphinfo
