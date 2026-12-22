#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2020 Glen Langston, Quiet Skies.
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

import glob
import os
import tempfile

import numpy as np
import pmt
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import radioastronomy
from ra_event_sink import ra_event_sink

VLEN = 64


def read(name):
    spectrum = radioastronomy.Spectrum()
    spectrum.read_spec_ast(name)
    return spectrum


class qa_ra_event_sink(gr_unittest.TestCase):

    def setUp(self):
        self.start = os.getcwd()
        self.directory = tempfile.TemporaryDirectory()
        os.mkdir(os.path.join(self.directory.name, "run"))
        os.chdir(os.path.join(self.directory.name, "run"))
        # the notes file holds an earlier bandwidth and frequency
        notes = radioastronomy.Spectrum(nChan=0, nSamples=VLEN)
        notes.bandwidthHz = 1.e6
        notes.centerFreqHz = 1400.e6
        notes.write_ascii_file("./", "Test.not")

    def tearDown(self):
        os.chdir(self.start)
        self.directory.cleanup()

    def make_sink(self):
        return ra_event_sink("Test.not", VLEN, 1420.e6, 6.e6, radioastronomy.INTRECORD,
                             "note", "observer", "telescope", "device", 21., 0., 45.)

    def run_event(self, tags):
        samples = np.arange(VLEN) + 1j
        tag_list = [gr.tag_utils.python_to_tag((0, pmt.intern(key), pmt.from_double(value), pmt.PMT_F))
                    for key, value in tags.items()]
        source = blocks.vector_source_c(samples, False, VLEN, tag_list)
        sink = self.make_sink()    # keep a reference while the flowgraph runs
        tb = gr.top_block()
        tb.connect(source, sink)
        tb.run()
        files = glob.glob("../events/*.eve")
        self.assertEqual(len(files), 1)
        return files[0]

    def test_001_setup_uses_running_values(self):
        self.make_sink()
        self.assertEqual(read("Test.not").bandwidthHz, 6.e6)
        self.assertEqual(read("Test.not").centerFreqHz, 1420.e6)

    def test_002_changes_are_recorded(self):
        sink = self.make_sink()
        sink.set_sample_rate(3.e6)
        sink.set_frequency(1421.e6)
        sink.set_gain(11.)
        notes = read("Test.not")
        self.assertEqual(notes.bandwidthHz, 3.e6)
        self.assertEqual(notes.centerFreqHz, 1421.e6)
        self.assertEqual(notes.gains[0], 11.)

    def test_003_event_file(self):
        name = self.run_event({"MJD": 61396.5, "UTC": 0.5, "PEAK": 1., "RMS": .1})
        self.assertEqual(os.path.basename(name), "26-12-22T120000_000.eve")
        event = read(name)
        self.assertEqual(event.bandwidthHz, 6.e6)
        self.assertEqual(event.centerFreqHz, 1420.e6)
        self.assertEqual(event.nSamples, VLEN)

    def test_004_event_file_without_utc_tag(self):
        name = self.run_event({"MJD": 61396.5, "PEAK": 1., "RMS": .1})
        self.assertEqual(os.path.basename(name), "26-12-22T120000_000.eve")


if __name__ == '__main__':
    gr_unittest.run(qa_ra_event_sink)
