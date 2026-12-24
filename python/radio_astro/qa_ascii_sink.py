#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import datetime
import glob
import os
import shutil
import threading
import time
import unittest.mock

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import ascii_sink, radioastronomy

from qa_helpers import BANDWIDTH, FREQUENCY, VLEN, RunInScratchFolder, TimedSource, block_folder, read_file


class qa_ascii_sink(RunInScratchFolder):

    def make_sink(self, nave, elevation=45., notes="Test.not"):
        return ascii_sink(notes, "observer", VLEN, FREQUENCY, BANDWIDTH, 180., elevation,
                          radioastronomy.INTRECORD, radioastronomy.OBSSURVEY, 4, nave,
                          "telescope", "device", 21., 12., 13.)

    def feed(self, sink, level, count):
        """Send equal spectra, one at a time, and return the output for the last one."""
        for _ in range(count):
            left = np.zeros(1, np.float32)
            self.assertEqual(sink.work([np.full((1, VLEN), level, np.float32)], [left]), 1)
            time.sleep(.001)    # an average that ends too early is not saved
        return left[0]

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
        self.assertEqual((saved.nmedian, saved.count), (4, 32))

    def test_new_average_length_starts_a_new_average(self):
        sink = self.make_sink(8)
        sink.work([np.full((3, VLEN), 5., np.float32)], [np.zeros(3, np.float32)])
        sink.set_nave(2)
        self.feed(sink, 1., 2)
        saved = read_file(glob.glob("../data/*.ast")[0])
        np.testing.assert_allclose(saved.ydataA[:VLEN], 2.)
        self.assertEqual(saved.nave, 2)

    def test_ground_spectra_are_saved_as_hot(self):
        sink = self.make_sink(2, elevation=-90.)
        sink.work([np.ones((2, VLEN), np.float32)], [np.zeros(2, np.float32)])
        self.assertEqual(len(glob.glob("../data/*.hot")), 1)

    def test_new_settings_start_a_new_average(self):
        for name, value in (("frequency", 1421.e6), ("bandwidth", 5.e6), ("azimuth", 90.), ("elevation", 30.),
                            ("gain1", 1.), ("gain2", 2.), ("gain3", 3.)):
            with self.subTest(setting=name):
                sink = self.make_sink(4)
                change = getattr(sink, "set_" + name)
                self.feed(sink, 5., 3)
                change(value)
                self.assertAlmostEqual(self.feed(sink, 5., 1), sink.average_sec)    # on its way already
                self.feed(sink, 3., 1)    # the receiver changed during this one
                self.feed(sink, 1., 2)
                change(value)             # nothing new, so the average goes on
                self.assertEqual(glob.glob("../data/*"), [])
                self.feed(sink, 1., 2)
                path, = glob.glob("../data/*")
                np.testing.assert_allclose(read_file(path).ydataA[:VLEN], 4.)
                os.remove(path)

    def test_a_setting_waits_for_the_file_in_progress(self):
        sink = self.make_sink(2)
        write, window = radioastronomy.Spectrum.write_ascii_file, []

        def write_slowly(*arguments, **options):
            if not window:
                window.append(threading.Thread(target=sink.set_frequency, args=(1421.e6,)))
                window[0].start()
                window[0].join(.2)
            write(*arguments, **options)

        with unittest.mock.patch.object(radioastronomy.Spectrum, "write_ascii_file", write_slowly):
            self.feed(sink, 1., 2)
            window[0].join()
        self.assertEqual(read_file(glob.glob("../data/*.ast")[0]).centerFreqHz, FREQUENCY)
        self.assertEqual(read_file("Test.not").centerFreqHz, 1421.e6)

    def test_new_notes_file_starts_as_a_copy_of_watch(self):
        watch = radioastronomy.Spectrum(nChan=VLEN)
        watch.tellat, watch.city = 38.43, "Morgantown"
        watch.write_ascii_file("./", "Watch.not")
        ascii_sink("New.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., 45., 0, 0, 4, 2, "telescope", "device", 1., 2., 3.)
        notes = read_file("New.not")
        self.assertAlmostEqual(notes.tellat, 38.43, places=5)
        self.assertEqual((notes.city, notes.centerFreqHz), ("Morgantown", FREQUENCY))

    def test_notes_that_describe_events(self):
        radioastronomy.Spectrum(nChan=0, nSamples=2 * VLEN).write_ascii_file("./", "Test.not")
        self.feed(self.make_sink(2), 3., 2)
        saved = read_file(glob.glob("../data/*.ast")[0])
        self.assertEqual((saved.nSpec, saved.nTime, saved.nChan), (1, 0, VLEN))
        np.testing.assert_allclose(saved.ydataA[:VLEN], 6.)

    def test_another_notes_file_keeps_the_settings_of_the_program(self):
        other = radioastronomy.Spectrum(nChan=2 * VLEN)
        other.tellat, other.gains = 38.43, [7., 7., 7., 7., 0.]
        other.write_ascii_file("./", "Other.not")
        sink = self.make_sink(2)
        sink.set_setup("Other.not")
        self.feed(sink, 3., 2)
        for name in (glob.glob("../data/*.ast")[0], "Other.not"):
            saved = read_file(name)
            self.assertAlmostEqual(saved.tellat, 38.43, places=5)
            self.assertEqual((saved.nChan, saved.centerFreqHz, saved.bandwidthHz), (VLEN, FREQUENCY, BANDWIDTH))
            self.assertEqual((saved.telel, saved.observer, saved.site), (45., "observer", "telescope"))
            self.assertEqual(saved.gains[:4], [21., 12., 13., 7.])

    def test_the_elevation_decides_between_hot_and_cold(self):
        sink = self.make_sink(2)
        sink.set_obstype(radioastronomy.OBSHOT)
        self.assertEqual(sink.get_obstype(), radioastronomy.OBSCOLD)
        sink.set_elevation(-90.)
        self.assertEqual(sink.get_obstype(), radioastronomy.OBSHOT)


    def test_files_of_the_same_second_are_all_kept(self):
        sinks = [self.make_sink(2), self.make_sink(2)]    # as for two horns
        with unittest.mock.patch.object(radioastronomy, "aveutcs",
                                        return_value=(datetime.datetime(2026, 12, 22, 12), 1.)):
            for level in (1., 2.):
                for i, sink in enumerate(sinks):
                    self.feed(sink, level + 10. * i, 2)
        names = [os.path.basename(path) for path in glob.glob("../data/*")]
        self.assertEqual(sorted(names), ["26-12-22T120000" + end for end in (".ast", "_2.ast", "_3.ast", "_4.ast")])
        self.assertEqual(sorted(read_file("../data/" + name).ydataA[5] for name in names), [2., 4., 22., 24.])

    def test_an_average_has_at_least_one_spectrum(self):
        sink = self.make_sink(0)
        self.feed(sink, 3., 1)
        saved = read_file(glob.glob("../data/*.ast")[0])
        self.assertEqual((saved.nave, saved.count), (1, 4))
        sink.set_nave(-2)
        self.assertEqual(sink.new_nave, 1)

    def test_observation_goes_on_if_a_file_cannot_be_written(self):
        sink = self.make_sink(2)
        shutil.rmtree("../data")    # as if the USB stick was pulled out
        self.feed(sink, 1., 2)
        os.mkdir("../data")
        self.feed(sink, 2., 2)
        path, = glob.glob("../data/*.ast")
        np.testing.assert_allclose(read_file(path).ydataA[:VLEN], 4.)
        os.remove("Test.not")
        os.mkdir("Test.not")
        sink.set_gain1(7.)          # the notes file cannot be written either

    def test_data_folder_beside_the_program(self):
        block_folder("../data")     # as for a program in the home folder, which cannot make /home/data
        sink = self.make_sink(2)
        self.feed(sink, 1., 2)
        self.assertEqual(len(glob.glob("data/*.ast")), 1)
        self.assertEqual(read_file("Test.not").datadir, "../data/")    # tried again at the next start

    def test_times_begin_with_the_data(self):
        period, nave = .1, 5
        nmedian = int(period * BANDWIDTH / VLEN)
        sink = ascii_sink("Test.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., 45., radioastronomy.INTRECORD, 0,
                          nmedian, nave, "telescope", "device", 21., 12., 13.)
        for _ in range(2):          # the program starts, and goes on after a pause
            time.sleep(1.)
            source, end = TimedSource(np.ones((nave + 2, VLEN), np.float32), period), blocks.null_sink(gr.sizeof_float)
            flowgraph = gr.top_block()
            flowgraph.connect(source, sink, end)
            flowgraph.run()
            path, = glob.glob("../data/*.ast")
            saved = read_file(path)
            self.assertAlmostEqual(saved.durationSec, nave * period, delta=.3)
            middle = source.sent[nave - 1] - nave * period / 2.
            self.assertAlmostEqual(saved.utc.replace(tzinfo=datetime.timezone.utc).timestamp(), middle, delta=.3)
            os.remove(path)


if __name__ == '__main__':
    gr_unittest.run(qa_ascii_sink)
