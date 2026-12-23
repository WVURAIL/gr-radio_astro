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

import datetime
import glob
import os

import numpy as np
import pmt
from gnuradio import blocks, gr, gr_unittest
from gnuradio.rail import event_log, event_sink, radioastronomy
from gnuradio.rail.mjd import mjd_to_datetime

from qa_helpers import (BANDWIDTH, FREQUENCY, VLEN, RunInScratchFolder, detector, pulses_in_noise,
                        read_file, read_log, tagged_events)


class qa_event_sink(RunInScratchFolder):

    def setUp(self):
        super().setUp()
        # Test.not describes spectra, this one events. It holds an earlier bandwidth and frequency
        notes = radioastronomy.Spectrum(nChan=0, nSamples=VLEN)
        notes.bandwidthHz = 1.e6
        notes.centerFreqHz = 1400.e6
        notes.write_ascii_file("./", "Event.not")

    def make_sink(self, notes="Event.not", length=VLEN, **gains):
        return event_sink(notes, length, FREQUENCY, BANDWIDTH, radioastronomy.INTRECORD,
                          "note", "observer", "telescope", "device", 21., 0., 45., **gains)

    def run_event(self, tags, sink=None):
        samples = np.arange(VLEN) + 1j
        tag_list = [gr.tag_utils.python_to_tag((0, pmt.intern(key), pmt.from_double(value), pmt.PMT_F))
                    for key, value in tags.items()]
        source = blocks.vector_source_c(samples, False, VLEN, tag_list)
        sink = sink or self.make_sink()    # keep a reference while the flowgraph runs
        tb = gr.top_block()
        tb.connect(source, sink)
        tb.run()
        files = glob.glob("../events/*.eve")
        self.assertEqual(len(files), 1)
        return files[0]

    def test_setup_uses_running_values(self):
        self.make_sink()
        self.assertEqual(read_file("Event.not").bandwidthHz, BANDWIDTH)
        self.assertEqual(read_file("Event.not").centerFreqHz, FREQUENCY)

    def test_changes_are_recorded(self):
        sink = self.make_sink()
        sink.set_sample_rate(3.e6)
        sink.set_frequency(1421.e6)
        sink.set_gain(11.)
        notes = read_file("Event.not")
        self.assertEqual(notes.bandwidthHz, 3.e6)
        self.assertEqual(notes.centerFreqHz, 1421.e6)
        self.assertEqual(notes.gains[0], 11.)

    def test_event_file(self):
        name = self.run_event({"MJD": 61396.5, "UTC": 0.5, "PEAK": 1., "RMS": .1})
        self.assertEqual(os.path.basename(name), "26-12-22T120000_000.eve")
        event = read_file(name)
        self.assertEqual(event.bandwidthHz, BANDWIDTH)
        self.assertEqual(event.centerFreqHz, FREQUENCY)
        self.assertEqual(event.nSamples, VLEN)

    def test_all_three_gains_are_recorded(self):
        sink = self.make_sink(gain2=5., gain3=7.)
        self.assertEqual(read_file("Event.not").gains[:3], [21., 5., 7.])
        sink.set_gain2(6.)
        sink.set_gain3(8.)
        self.assertEqual(read_file("Event.not").gains[:3], [21., 6., 8.])
        name = self.run_event({"MJD": 61396.5, "PEAK": 1., "RMS": .1}, sink)
        self.assertEqual(read_file(name).gains[:3], [21., 6., 8.])

    def test_programs_with_one_gain_keep_the_others_in_the_notes(self):
        notes = read_file("Event.not")
        notes.gains[:3] = 1., 2., 3.
        notes.write_ascii_file("./", "Event.not")
        name = self.run_event({"MJD": 61396.5, "PEAK": 1., "RMS": .1})
        self.assertEqual(read_file(name).gains[:3], [21., 2., 3.])

    def test_event_file_without_utc_tag(self):
        name = self.run_event({"MJD": 61396.5, "PEAK": 1., "RMS": .1})
        self.assertEqual(os.path.basename(name), "26-12-22T120000_000.eve")

    def test_events_that_arrive_together_are_all_recorded(self):
        # the clock can also step back a little between two events
        times = .5, .5 - 2e-9, .5 + 1e-9
        source = tagged_events([{"PEAK": i + 1., "RMS": .1, "MJD": 60000. + time, "UTC": time}
                                for i, time in enumerate(times)])
        sink = self.make_sink("Test.not")
        flowgraph = gr.top_block()
        flowgraph.connect(source, sink)
        flowgraph.run()
        found = []
        for path in glob.glob("../events/*.eve"):
            event = read_file(path)
            self.assertAlmostEqual(np.hypot(event.ydataA, event.ydataB).max(), event.epeak, places=4)
            found.append(event.epeak)
        self.assertEqual(sorted(found), [1., 2., 3.])

    def test_files_and_log_describe_the_same_events(self):
        length, strengths = 256, (1., 2., 3., 4.)
        data = pulses_in_noise(length, ((2100, 1.), (5200, -2.), (10300, 3.j), (13100, -4.j)))
        source = blocks.vector_source_c(data.ravel().tolist(), False, length)
        slowly = blocks.throttle(gr.sizeof_gr_complex * length, 60.)    # file names are in milliseconds
        detect, sink = detector(length), self.make_sink("Test.not", length)
        log = event_log("", "test", length, BANDWIDTH)
        flowgraph = gr.top_block()
        flowgraph.connect(source, slowly, detect, sink)
        flowgraph.connect(detect, log)
        flowgraph.run()
        logged = [(float(row[0]), float(row[6])) for row in read_log() if len(row) == 10]
        files = sorted(glob.glob("../events/*.eve"))
        self.assertEqual((len(files), len(logged)), (4, 4))
        for path, strength, (mjd, peak) in zip(files, strengths, logged):
            event = read_file(path)
            magnitude = np.hypot(event.ydataA, event.ydataB)
            self.assertEqual(int(magnitude.argmax()), length // 2)
            for value in (magnitude.max(), event.epeak, peak):
                self.assertAlmostEqual(value, strength, places=4)
            self.assertAlmostEqual(event.emjd, mjd, places=9)
            when = mjd_to_datetime(event.emjd)
            self.assertLess(abs(when - event.utc), datetime.timedelta(microseconds=5))
            name = datetime.datetime.strptime(os.path.basename(path), "%y-%m-%dT%H%M%S_%f.eve")
            self.assertLess(abs(when - name), datetime.timedelta(milliseconds=2))
            self.assertEqual((event.bandwidthHz, event.centerFreqHz, event.nSamples), (BANDWIDTH, FREQUENCY, length))
            self.assertEqual(event.observer, "observer")


if __name__ == '__main__':
    gr_unittest.run(qa_event_sink)
