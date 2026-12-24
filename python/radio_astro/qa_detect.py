#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import datetime

import numpy as np
import pmt
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import detect
from gnuradio.radio_astro.mjd import datetime_to_mjd, mjd_to_datetime

from qa_helpers import BANDWIDTH, FREQUENCY, TimedSource, detector, pulses_in_noise, run_vectors


def run_samples(block, data):
    return run_vectors(block, data, blocks.vector_source_c, blocks.vector_sink_c)


class qa_detect(gr_unittest.TestCase):
    PULSES = ((2100, 1.), (5200, -2.), (10300, 3.j), (13100, -4.j))    # sample number and value, for 256-sample vectors
    STRENGTHS = 1., 2., 3., 4.

    def test_unsupported_lengths_are_refused(self):
        for length in (16, 32768):
            with self.assertRaises(ValueError):
                detect(length, 6., FREQUENCY, BANDWIDTH, 0., 2)

    def test_each_event_is_centered_and_has_its_own_tags(self):
        for length in (256, 4096):
            with self.subTest(length=length):
                pulses = [(sample * length // 256, value) for sample, value in self.PULSES]
                before = datetime.datetime.now(datetime.timezone.utc)
                output, sink = run_samples(detector(length), pulses_in_noise(length, pulses))
                magnitude = np.abs(output[1:])    # the first output shows the start of the data
                np.testing.assert_allclose(magnitude.max(axis=1), self.STRENGTHS, atol=1e-5)
                np.testing.assert_array_equal(magnitude.argmax(axis=1), length // 2)
                tags = [{} for _ in output]
                for tag in sink.tags():
                    tags[tag.offset][pmt.symbol_to_string(tag.key)] = pmt.to_python(tag.value)
                now = datetime_to_mjd(before.replace(tzinfo=None))
                for event, strength in zip(tags[1:], self.STRENGTHS):
                    self.assertAlmostEqual(event["PEAK"], strength, places=4)
                    # the noise average can include the pulse itself
                    self.assertAlmostEqual(event["RMS"], .05 * np.sqrt(2.), delta=.03)
                    self.assertAlmostEqual(event["MJD"], now, delta=60. / 86400.)
                    self.assertAlmostEqual(event["UTC"], event["MJD"] % 1., delta=1e-9)

    def test_event_times(self):
        # 20 kHz makes delays easy to see: one vector lasts 13 ms and the detector's buffer 205 ms
        rate, length = 2.e4, 256
        pulses = [(3000 + 5000 * i, 1.) for i in range(5)]
        source = TimedSource(pulses_in_noise(length, pulses, vectors=120), length / rate)
        sink = blocks.vector_sink_c(length)
        flowgraph = gr.top_block()
        flowgraph.connect(source, detector(length, bandwidth=rate), sink)
        flowgraph.run()
        found = [mjd_to_datetime(pmt.to_python(tag.value)) for tag in sink.tags()
                 if pmt.symbol_to_string(tag.key) == "MJD"]
        self.assertEqual(len(found), len(pulses))
        errors = []
        for event, (sample, _) in zip(found, pulses):
            vector, position = divmod(sample, length)
            arrived = source.sent[vector] - (length - position) / rate
            errors.append(event.replace(tzinfo=datetime.timezone.utc).timestamp() - arrived)
        self.assertLess(abs(np.median(errors)), 2.e-2, errors)

    def test_events_in_one_call_all_come_out(self):
        for length in (256, 1000):
            pulses = [(20000 + 1100 * i, i + 1.) for i in range(8)]
            output, sink = run_samples(detect(length, 6., FREQUENCY, BANDWIDTH, 0., 2),
                                       pulses_in_noise(length, pulses, vectors=40000 // length))
            magnitude = np.abs(output[1:])
            np.testing.assert_allclose(magnitude.max(axis=1), np.arange(1., 9.), atol=1e-5)
            np.testing.assert_array_equal(magnitude.argmax(axis=1), length // 2)
            peaks = [(tag.offset, pmt.to_python(tag.value)) for tag in sink.tags()
                     if pmt.symbol_to_string(tag.key) == "PEAK"]
            np.testing.assert_allclose(peaks, [(i, i) for i in range(1, 9)], atol=1e-5)

    def test_weak_signals_are_searched_from_the_start(self):
        output, _ = run_samples(detector(256), pulses_in_noise(256, self.PULSES) * .05)
        np.testing.assert_allclose(np.abs(output[1:]).max(axis=1), np.array(self.STRENGTHS) * .05, rtol=1e-4)

    def test_noise_level_of_weak_and_strong_signals(self):
        for scale in (1e-4, 1e6):
            with self.subTest(scale=scale):
                data = (pulses_in_noise(256, self.PULSES[:1]) * scale).astype(np.complex64)
                _, sink = run_samples(detector(256), data)
                level, = [pmt.to_python(tag.value) for tag in sink.tags() if pmt.symbol_to_string(tag.key) == "RMS"]
                self.assertAlmostEqual(level / scale, .05 * np.sqrt(2.), delta=.03)

    def test_too_small_bandwidths_are_refused(self):
        for bandwidth in (-1., 0., 2.4):    # the last one is in MHz
            with self.assertRaises(ValueError):
                detector(256, bandwidth=bandwidth)

    def test_monitoring_passes_the_input_without_event_tags(self):
        block = detector(256)
        block.set_mode(0)
        data = pulses_in_noise(256, self.PULSES)
        output, sink = run_samples(block, data)
        np.testing.assert_array_equal(output, data)
        self.assertNotIn("PEAK", [pmt.symbol_to_string(tag.key) for tag in sink.tags()])

    def test_monitoring_passes_vectors_that_arrive_together(self):
        block = detect(256, 6., FREQUENCY, BANDWIDTH, 0., 0)
        block.set_min_noutput_items(8)
        data = pulses_in_noise(256, self.PULSES)
        output, _ = run_samples(block, data)
        np.testing.assert_array_equal(output, data)

    def test_noise_alone_gives_no_event(self):
        _, sink = run_samples(detector(256, 8.), pulses_in_noise(256))
        self.assertNotIn("PEAK", [pmt.symbol_to_string(tag.key) for tag in sink.tags()])


if __name__ == '__main__':
    gr_unittest.run(qa_detect)
