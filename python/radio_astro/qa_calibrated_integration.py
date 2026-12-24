#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import contextlib
import copy
import io
import os
import threading
import time
import unittest.mock

import numpy as np
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import calibrated_integration, filters, radioastronomy
from gnuradio.radio_astro.radioastronomy import (INTRECORD, INTSAVE, INTWAIT, OBSCOLD, OBSHOT, OBSREF, OBSSURVEY,
                                          UNITBASELINE, UNITCOUNTS, UNITDB, UNITKELVIN)

from qa_helpers import BANDWIDTH, FREQUENCY, VLEN, RunInScratchFolder, TimedSource, read_file


class qa_calibrated_integration(RunInScratchFolder):

    def make_block(self, inttype=INTWAIT, obstype=OBSSURVEY, elevation=90., notes="Test.not"):
        return calibrated_integration(notes, "observer", VLEN, FREQUENCY, BANDWIDTH, 180., elevation,
                                      inttype, obstype, 4, UNITCOUNTS, 300., 10.)

    def feed(self, block, level, count=30):
        """Send equal spectra, one at a time, and return the five outputs for the last one."""
        for _ in range(count):
            out = [np.zeros((1, VLEN), np.float32) for _ in range(5)]
            self.assertEqual(block.work([np.full((1, VLEN), level, np.float32)], out), 1)
        return [spectrum[0] for spectrum in out]

    def test_calibration_in_kelvins(self):
        # a receiver at 90 K with a gain of 0.01 counts per kelvin
        block = self.make_block()
        block.set_elevation(-90.)
        block.set_obstype(OBSHOT)
        self.feed(block, 3.9, 3)    # the average starts from the last spectrum before recording
        block.set_inttype(INTRECORD)
        latest, average, hot, _, _ = self.feed(block, 3.9)
        for spectrum in (latest, average, hot):
            np.testing.assert_allclose(spectrum, 3.9, rtol=1e-5)
        block.set_inttype(INTWAIT)
        self.feed(block, 1.0, 1)
        block.set_elevation(90.)
        block.set_obstype(OBSCOLD)
        block.set_inttype(INTRECORD)
        np.testing.assert_allclose(self.feed(block, 1.0)[3], 1.0, rtol=1e-5)
        block.set_obstype(OBSSURVEY)
        block.set_units(UNITKELVIN)
        self.assertIn("elvin", radioastronomy.unitlabels[2])
        latest, average, hot, cold, _ = self.feed(block, 1.0)
        for spectrum in (latest, average, cold):
            np.testing.assert_allclose(spectrum, 100., rtol=1e-3)
        np.testing.assert_allclose(hot, 390., rtol=1e-3)    # the hot load on the same scale

    def test_every_spectrum_is_counted_once(self):
        # However slowly the spectra arrive, GNU Radio must not call the block before there is a new one.
        numbers = np.arange(1., 41.)
        source = TimedSource(np.tile(numbers[:, None], VLEN).astype(np.float32), .005)
        block, sinks = self.make_block(INTRECORD), [blocks.vector_sink_f(VLEN) for _ in range(5)]
        flowgraph = gr.top_block()
        flowgraph.connect(source, block)
        for port, sink in enumerate(sinks):
            flowgraph.connect((block, port), sink)
        flowgraph.run()
        latest, average = (np.array(sink.data()).reshape(-1, VLEN)[:, 5] for sink in sinks[:2])
        np.testing.assert_array_equal(latest, numbers)
        np.testing.assert_allclose(average, np.cumsum(numbers) / numbers, rtol=1e-6)
        self.assertEqual(block.nintegrate, 40)

    def test_long_averages_stay_exact(self):
        # with powers of two, the sum shows which spectra it contains
        block = self.make_block()
        self.feed(block, 1., 1)
        block.set_inttype(INTRECORD)
        for i in range(1, 40):
            self.feed(block, 2. ** i, 1)
        np.testing.assert_array_equal(block.ave.ydataB, 2. ** 40 - 1.)
        self.assertEqual(block.nintegrate, 40)

    def test_new_settings_start_a_new_average(self):
        for name, value in (("frequency", 1421.e6), ("bandwidth", 5.e6), ("azimuth", 90.), ("elevation", 30.)):
            with self.subTest(setting=name):
                block = self.make_block(INTRECORD)
                change = getattr(block, "set_" + name)
                self.feed(block, 5., 3)
                change(value)
                self.feed(block, 5., 1)    # already on its way when the setting changed
                self.feed(block, 3., 1)    # the receiver changed during this one
                np.testing.assert_array_equal(self.feed(block, 1., 4)[1], 1.)
                self.assertEqual(block.nintegrate, 4)
                change(value)              # nothing new, so the average goes on
                np.testing.assert_array_equal(self.feed(block, 2., 4)[1], 1.5)
                self.assertEqual(block.nintegrate, 8)

    def test_a_setting_waits_for_the_spectrum_in_progress(self):
        # the window changes a setting while a hot load is being saved
        block = self.make_block(INTSAVE, OBSHOT, -90.)
        write, window = radioastronomy.Spectrum.write_ascii_file, []

        def write_slowly(*arguments, **options):
            window.append(threading.Thread(target=block.set_frequency, args=(1421.e6,)))
            window[0].start()
            window[0].join(.2)
            write(*arguments, **options)

        with unittest.mock.patch.object(radioastronomy.Spectrum, "write_ascii_file", write_slowly):
            self.feed(block, 3., 21)
        window[0].join()
        self.assertEqual(read_file("Hot.hot").centerFreqHz, FREQUENCY)
        self.assertEqual(block.hot.centerFreqHz, 1421.e6)

    def test_every_spectrum_has_the_pointing(self):
        block = self.make_block()
        block.set_azimuth(10.)
        block.set_elevation(20.)
        for name in ("obs", "ave", "hot", "cold", "ref"):
            spectrum = getattr(block, name)
            self.assertEqual((spectrum.telaz, spectrum.telel), (10., 20.), name)

    def test_the_elevation_decides_between_hot_and_cold(self):
        block = self.make_block(INTRECORD, OBSHOT, -90.)
        self.feed(block, 4.)
        block.set_elevation(90.)    # the horn turns to the sky, with Hot/Cold still selected
        _, _, hot, cold, _ = self.feed(block, 1.)
        np.testing.assert_array_equal(hot, 4.)
        np.testing.assert_array_equal(cold, 1.)

    def test_calibration_files(self):
        # the notes file describes an earlier observation, of events
        notes = radioastronomy.Spectrum(nChan=0, nSamples=2 * VLEN)
        notes.observer, notes.device, notes.durationSec, notes.nmedian = "someone", "receiver", 999., 7
        notes.telaz, notes.telel, notes.gains[0] = 1., 2., 33.
        notes.tellon, notes.tellat = -79.84, 38.43
        notes.write_ascii_file("./", "Event.not")
        level = np.arange(10., 10. + VLEN)
        expected = level.copy()
        expected[0] = level[2]    # the first channel gets a neighbor's value
        for name, obstype, elevation in (("Hot.hot", OBSHOT, -90.), ("Cold.ast", OBSCOLD, 90.), ("Ref.ast", OBSREF, 45.)):
            with self.subTest(name=name):
                block = self.make_block(INTSAVE, obstype, elevation, "Event.not")
                self.feed(block, level, 20)
                self.assertFalse(os.path.exists(name))
                time.sleep(.01)
                out = self.feed(block, level, 1)
                saved = read_file(name)
                self.assertEqual((saved.nSpec, saved.nTime, saved.nChan, saved.refChan), (1, 0, VLEN, VLEN / 2))
                np.testing.assert_allclose(saved.ydataA[:VLEN], 21. * expected)
                self.assertEqual((saved.nave, saved.nmedian, saved.count), (21, 4, 84))
                self.assertEqual((saved.centerFreqHz, saved.bandwidthHz), (FREQUENCY, BANDWIDTH))
                self.assertEqual((saved.telaz, saved.telel, saved.observer), (180., elevation, "observer"))
                self.assertEqual((saved.device, saved.gains[0]), ("receiver", 33.))    # only the notes have these
                # the sky position is that of the data, at the telescope in the notes
                now = copy.deepcopy(saved)
                now.azel2radec()
                np.testing.assert_allclose((saved.ra, saved.dec, saved.gallon), (now.ra, now.dec, now.gallon), atol=.02)
                self.assertTrue(.01 <= saved.durationSec < 10., saved.durationSec)
                # the file has the sum, the plots go on with the average
                port = {OBSHOT: 2, OBSCOLD: 3, OBSREF: 4}[obstype]
                np.testing.assert_allclose(out[port], expected, rtol=1e-6)
                block.set_obstype(OBSSURVEY)
                np.testing.assert_allclose(self.feed(block, level, 1)[port], expected, rtol=1e-6)
                # a new program starts with this calibration
                np.testing.assert_allclose(self.feed(self.make_block(), level, 1)[port], expected, rtol=1e-6)

    def test_a_new_gain_starts_a_new_calibration(self):
        def set_gain(gain):    # as the recording block does
            notes = radioastronomy.Spectrum(nChan=VLEN)
            notes.gains[0] = gain
            notes.write_ascii_file("./", "Test.not")

        set_gain(20.)
        block = self.make_block(INTSAVE, OBSHOT, -90.)
        self.feed(block, 1., 21)
        set_gain(30.)
        self.feed(block, 10., 60)    # while saving
        saved = read_file("Hot.hot")
        self.assertEqual(saved.gains[0], 30.)
        np.testing.assert_allclose(saved.ydataA[:VLEN] / saved.nave, 10.)
        block.set_inttype(INTRECORD)
        self.feed(block, 10., 30)
        set_gain(40.)                # before saving
        block.set_inttype(INTSAVE)
        self.feed(block, 100., 40)
        saved = read_file("Hot.hot")
        self.assertEqual(saved.gains[0], 40.)
        np.testing.assert_allclose(saved.ydataA[:VLEN] / saved.nave, 100.)
        block.set_inttype(INTRECORD)
        self.feed(block, 1., 30)
        set_gain(50.)                # while averaging
        self.feed(block, 100., 60)
        np.testing.assert_allclose(block.ave.ydataA, 100.)
        np.testing.assert_allclose(block.hot.ydataA, 100.)

    def test_a_mistake_in_the_notes_file(self):
        block = self.make_block(INTSAVE, OBSHOT, -90.)
        with open("Test.not", "rb") as notes:
            lines = notes.readlines()
        for mistake in (b"# \n", "# OBSERVER  = J\u00fcrgen\n".encode("latin-1"), b"# SECONDS   = many\n"):
            with self.subTest(mistake):
                with open("Test.not", "wb") as notes:
                    notes.writelines(lines[:3] + [mistake] + lines[3:])
                with contextlib.suppress(FileNotFoundError):
                    os.remove("Hot.hot")
                block.set_inttype(INTRECORD)
                block.set_inttype(INTSAVE)
                self.feed(block, 5., 50)
                saved = read_file("Hot.hot")
                np.testing.assert_allclose(saved.ydataA[:VLEN] / saved.nave, 5.)

    def test_the_input_is_not_changed(self):
        # other blocks read the same buffer
        for units in (UNITCOUNTS, UNITDB, UNITKELVIN, UNITBASELINE):
            block = self.make_block()
            block.set_units(units)
            spectra = np.tile(np.arange(10., 10. + VLEN, dtype=np.float32), (3, 1))
            before = spectra.copy()
            block.work([spectra], [np.zeros((3, VLEN), np.float32) for _ in range(5)])
            np.testing.assert_array_equal(spectra, before)

    def test_plots_without_a_calibration(self):
        block = self.make_block()
        block.set_units(UNITDB)
        for spectrum in self.feed(block, 100., 1):
            self.assertTrue(np.isfinite(spectrum).all())
        np.testing.assert_allclose(self.feed(block, 100., 1)[0], 20.)

    def test_fit_region_does_not_depend_on_the_notes_file(self):
        notes = radioastronomy.Spectrum(nChan=2 * VLEN)
        notes.write_ascii_file("./", "Long.not")
        np.testing.assert_array_equal(self.make_block(notes="Long.not").xfit, self.make_block().xfit)

    def test_filters(self):
        data = np.random.default_rng(3).normal(0., 1., 50)
        original = data.copy()
        for name, average in (("median", np.median), ("smooth", np.mean)):
            for width in (2, 3):
                expected = [average(original[max(0, i - width):i + width + 1]) for i in range(len(data))]
                np.testing.assert_allclose(getattr(filters, name)(data, width), expected, err_msg=name)
        np.testing.assert_array_equal(data, original)

    def test_another_notes_file_keeps_the_settings_of_the_program(self):
        radioastronomy.Spectrum(nChan=2 * VLEN).write_ascii_file("./", "Other.not")
        block = self.make_block(elevation=30.)
        block.set_setup("Other")
        self.assertEqual(block.get_setup(), "Other.not")
        self.assertEqual((block.obs.nChan, block.obs.centerFreqHz, block.obs.bandwidthHz), (VLEN, FREQUENCY, BANDWIDTH))
        self.assertEqual((block.obs.telel, block.obs.nmedian, block.obs.observer), (30., 4, "observer"))


    def test_no_data_folder_is_made(self):
        self.make_block()
        self.assertEqual(os.listdir(".."), ["run"])

    def test_calibration_goes_on_if_a_file_cannot_be_written(self):
        block = self.make_block(INTSAVE, OBSHOT, -90.)
        os.mkdir("Hot.hot")
        np.testing.assert_allclose(self.feed(block, 3., 21)[2], 3.)
        os.rmdir("Hot.hot")
        self.feed(block, 3., 20)
        self.assertEqual(read_file("Hot.hot").nave, 41)

    def messages(self, block):
        """Send a spectrum and return what the block prints about the hot and cold spectra."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.feed(block, 2., 3)
        return printed.getvalue().count("hot load")

    def test_kelvins_need_hot_and_cold_spectra_with_the_same_settings(self):
        block = self.make_block(INTSAVE, OBSHOT, -90.)
        block.set_units(UNITKELVIN)
        self.assertEqual(self.messages(block), 1)     # there is no cold spectrum yet
        self.feed(block, 4., 30)
        block.set_elevation(90.)
        self.feed(block, 1., 30)
        block.set_obstype(OBSSURVEY)
        self.assertEqual(self.messages(block), 0)
        block.set_bandwidth(5.e6)
        self.assertEqual(self.messages(block), 1)
        self.assertEqual(self.messages(block), 0)     # once is enough
        block.set_bandwidth(BANDWIDTH)
        self.assertEqual(self.messages(block), 0)     # they fit again
        # a new program reads the files
        for bandwidth, count in ((BANDWIDTH, 0), (5.e6, 1)):
            new = calibrated_integration("Test.not", "observer", VLEN, FREQUENCY, bandwidth, 180., 90.,
                                         INTWAIT, OBSSURVEY, 4, UNITKELVIN, 300., 10.)
            self.assertEqual(self.messages(new), count)

    def test_times_begin_with_the_data(self):
        period, count = .1, 5
        block = self.make_block(INTRECORD)
        block.set_nmedian(int(period * BANDWIDTH / VLEN))
        for _ in range(2):          # the program starts, and goes on after a pause
            time.sleep(1.)
            source = TimedSource(np.ones((count, VLEN), np.float32), period)
            sinks = [blocks.null_sink(gr.sizeof_float * VLEN) for _ in range(5)]
            flowgraph = gr.top_block()
            flowgraph.connect(source, block)
            for port, sink in enumerate(sinks):
                flowgraph.connect((block, port), sink)
            flowgraph.run()
            self.assertEqual(block.nintegrate, count)
            self.assertAlmostEqual(block.ave.durationSec, count * period, delta=.3)


if __name__ == '__main__':
    gr_unittest.run(qa_calibrated_integration)
