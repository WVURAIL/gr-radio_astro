# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the blocks that Glen Langston's NSF programs use."""
import ast
import configparser
import datetime
import glob
import inspect
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pmt
from gnuradio import blocks, dspira, gr
from gnuradio.dspira import jdutil, radioastronomy

ROOT = Path(__file__).resolve().parents[2]
NSF = ROOT / "applications/nsf"
VLEN = 64
BANDWIDTH = 6.e6
FREQUENCY = 1420.4e6


def run_vectors(block, data, source=blocks.vector_source_f, sink=blocks.vector_sink_f):
    """Send an array of vectors through a block and return its output vectors."""
    vlen = data.shape[1]
    flowgraph = gr.top_block()
    output = sink(vlen)
    flowgraph.connect(source(data.ravel().tolist(), False, vlen), block, output)
    flowgraph.run()
    return np.array(output.data()).reshape(-1, vlen), output


def trimmed_mean(data, n):
    """Average of each group of n vectors without its lowest and highest values."""
    groups = data[:len(data) // n * n].reshape(-1, n, data.shape[1])
    return (groups.sum(axis=1) - groups.min(axis=1) - groups.max(axis=1)) / (n - 2)


class RunInScratchFolder(unittest.TestCase):
    """The blocks read notes from ./ and write to ../data, ../events and ../eventlog."""

    def setUp(self):
        self.start = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.mkdir(os.path.join(self.folder.name, "run"))
        os.chdir(os.path.join(self.folder.name, "run"))
        notes = radioastronomy.Spectrum(nChan=VLEN)
        notes.bandwidthHz = 1.e6
        notes.centerFreqHz = 1400.e6
        notes.write_ascii_file("./", "Test.not")

    def tearDown(self):
        os.chdir(self.start)
        self.folder.cleanup()


class AveragingBlocks(unittest.TestCase):
    def setUp(self):
        self.data = np.random.default_rng(1).normal(10., 1., (48, VLEN)).astype(np.float32)

    def test_medians_drop_the_extremes(self):
        for block in (dspira.vmedian, dspira.ra_vmedian):
            for n in (3, 4, 6):
                with self.subTest(block=block.__name__, n=n):
                    output, _ = run_vectors(block(VLEN, n), self.data)
                    expected = trimmed_mean(self.data, n)
                    # the C++ block needs a few more spectra to finish the last average
                    self.assertGreaterEqual(len(output), len(expected) - 1)
                    np.testing.assert_allclose(output, expected[:len(output)], rtol=1e-5)

    def test_unsupported_lengths_are_refused(self):
        for length in (16, 4096):
            with self.assertRaises(ValueError):
                dspira.detect(length, 6., FREQUENCY, BANDWIDTH, 0., 2)
        for length in (16, 32768):
            with self.assertRaises(ValueError):
                dspira.vmedian(length, 4)

    def test_median_removes_a_spike(self):
        self.data[1, 5] = 1.e4
        output, _ = run_vectors(dspira.vmedian(VLEN, 4), self.data)
        self.assertLess(output[0, 5], 20.)

    def test_average(self):
        output, _ = run_vectors(dspira.ra_vave(VLEN, 6), self.data)
        np.testing.assert_allclose(output, self.data.reshape(8, 6, VLEN).mean(axis=1), rtol=1e-5)


class EventDetection(RunInScratchFolder):
    LENGTH = 256
    PULSES = ((8, 1.), (20, 2.), (40, 3.))    # vector number and strength

    def samples(self, pulses=()):
        # The detector finds a pulse about 4000 samples after it arrives.
        noise = np.random.default_rng(2).normal(0., .05, (60 * self.LENGTH, 2))
        data = (noise[:, 0] + 1j * noise[:, 1]).astype(np.complex64)
        for vector, strength in pulses:
            data[vector * self.LENGTH + 77] = strength
        return data.reshape(-1, self.LENGTH)

    def detector(self, nsigma=6.):
        block = dspira.detect(self.LENGTH, nsigma, FREQUENCY, BANDWIDTH, 0., 2)
        block.set_max_noutput_items(1)    # it outputs one event per call, the last one it finds
        return block

    def test_each_event_is_centered_and_has_its_own_tags(self):
        before = datetime.datetime.now(datetime.timezone.utc)
        output, sink = run_vectors(self.detector(), self.samples(self.PULSES),
                                   blocks.vector_source_c, blocks.vector_sink_c)
        magnitude = np.abs(output[1:])    # the first output shows the start of the data
        np.testing.assert_allclose(magnitude.max(axis=1), [1., 2., 3.], atol=1e-5)
        np.testing.assert_array_equal(magnitude.argmax(axis=1), self.LENGTH // 2)
        tags = [{} for _ in output]
        for tag in sink.tags():
            tags[tag.offset][pmt.symbol_to_string(tag.key)] = pmt.to_python(tag.value)
        now = jdutil.datetime_to_mjd(before.replace(tzinfo=None))
        for event, strength in zip(tags[1:], (1., 2., 3.)):
            self.assertAlmostEqual(event["PEAK"], strength, places=4)
            self.assertAlmostEqual(event["RMS"], .05 * np.sqrt(2.), delta=.01)
            self.assertAlmostEqual(event["MJD"], now, delta=60. / 86400.)
            self.assertAlmostEqual(event["UTC"], now % 1., delta=60. / 86400.)

    def test_noise_alone_gives_no_event(self):
        _, sink = run_vectors(self.detector(8.), self.samples(), blocks.vector_source_c, blocks.vector_sink_c)
        self.assertNotIn("PEAK", [pmt.symbol_to_string(tag.key) for tag in sink.tags()])

    def test_files_and_log_describe_the_same_events(self):
        flowgraph = gr.top_block()
        data = self.samples(self.PULSES)
        source = blocks.vector_source_c(data.ravel().tolist(), False, self.LENGTH)
        slowly = blocks.throttle(gr.sizeof_gr_complex * self.LENGTH, 60.)    # file names are in milliseconds
        detect = self.detector()
        sink = dspira.ra_event_sink("Test.not", self.LENGTH, FREQUENCY, BANDWIDTH, radioastronomy.INTRECORD,
                                    "note", "observer", "telescope", "device", 21., 0., 45.)
        log = dspira.ra_event_log("", "test", self.LENGTH, BANDWIDTH)
        flowgraph.connect(source, slowly, detect, sink)
        flowgraph.connect(detect, log)
        flowgraph.run()
        logs = glob.glob("../eventlog/Event-*.log")
        self.assertEqual(len(logs), 1)
        logged = [line.split() for line in open(logs[0]) if not line.startswith("#")]
        logged = [(float(row[0]), float(row[6])) for row in logged if len(row) == 10]
        files = sorted(glob.glob("../events/*.eve"))
        self.assertEqual((len(files), len(logged)), (3, 3))
        for path, strength, (mjd, peak) in zip(files, (1., 2., 3.), logged):
            event = radioastronomy.Spectrum()
            event.read_spec_ast(path)
            magnitude = np.hypot(event.ydataA, event.ydataB)
            self.assertEqual(int(magnitude.argmax()), self.LENGTH // 2)
            for value in (magnitude.max(), event.epeak, peak):
                self.assertAlmostEqual(value, strength, places=4)
            self.assertAlmostEqual(event.emjd, mjd, places=9)
            self.assertEqual((event.bandwidthHz, event.centerFreqHz, event.nSamples), (BANDWIDTH, FREQUENCY, self.LENGTH))


class SpectrumBlocks(RunInScratchFolder):
    def sink(self, nave, elevation=45.):
        return dspira.ra_ascii_sink("Test.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., elevation,
                                    radioastronomy.INTRECORD, radioastronomy.OBSSURVEY, 4, nave,
                                    "telescope", "device", 21., 12., 13.)

    def test_saved_average_uses_each_spectrum_once(self):
        # whatever number of spectra GNU Radio passes to the block at a time
        data = np.array([np.full(VLEN, 2. ** i) for i in range(8)], dtype=np.float32)
        flowgraph = gr.top_block()
        sink, left = self.sink(8), blocks.vector_sink_f()
        flowgraph.connect(blocks.vector_source_f(data.ravel().tolist(), False, VLEN), sink, left)
        flowgraph.run()
        self.assertEqual(len(left.data()), len(data))
        files = glob.glob("../data/*.ast")
        self.assertEqual(len(files), 1)
        saved = radioastronomy.Spectrum()
        saved.read_spec_ast(files[0])
        np.testing.assert_allclose(saved.ydataA[:VLEN], data.sum(axis=0), rtol=1e-5)
        self.assertEqual((saved.bandwidthHz, saved.centerFreqHz, saved.nave), (BANDWIDTH, FREQUENCY, 8))
        self.assertEqual(saved.gains[:3], [21., 12., 13.])

    def test_ground_spectra_are_saved_as_hot(self):
        sink = self.sink(2, elevation=-90.)
        sink.work([np.ones((2, VLEN), np.float32)], [np.zeros(2, np.float32)])
        self.assertEqual(len(glob.glob("../data/*.hot")), 1)

    def test_calibration_in_kelvins(self):
        block = dspira.ra_integrate("Test.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., 90.,
                                    radioastronomy.INTWAIT, radioastronomy.OBSSURVEY, 4,
                                    radioastronomy.UNITCOUNTS, 300., 10.)

        def feed(level, count=30):
            for _ in range(count):
                out = [np.zeros((1, VLEN), np.float32) for _ in range(5)]
                self.assertEqual(block.work([np.full((1, VLEN), level, np.float32)], out), 1)
            return [spectrum[0] for spectrum in out]

        # a receiver at 90 K with a gain of 0.01 counts per kelvin
        block.set_elevation(-90.)
        block.set_obstype(radioastronomy.OBSHOT)
        feed(3.9, 1)    # the average starts from the last spectrum before recording
        block.set_inttype(radioastronomy.INTRECORD)
        latest, average, hot, _, _ = feed(3.9)
        for spectrum in (latest, average, hot):
            np.testing.assert_allclose(spectrum, 3.9, rtol=1e-5)
        block.set_inttype(radioastronomy.INTWAIT)
        feed(1.0, 1)
        block.set_elevation(90.)
        block.set_obstype(radioastronomy.OBSCOLD)
        block.set_inttype(radioastronomy.INTRECORD)
        np.testing.assert_allclose(feed(1.0)[3], 1.0, rtol=1e-5)
        block.set_obstype(radioastronomy.OBSSURVEY)
        block.set_units(2)
        self.assertIn("elvin", radioastronomy.unitlabels[2])
        np.testing.assert_allclose(feed(1.0)[1], 100., rtol=1e-3)

    def test_example_spectra_can_be_read(self):
        files = sorted((NSF / "example-spectra").glob("*.*"))
        self.assertEqual(len(files), 17)
        for path in files:
            spectrum = radioastronomy.Spectrum()
            spectrum.read_spec_ast(str(path))
            self.assertEqual(spectrum.nChan, 1024, path.name)
            self.assertEqual(spectrum.bandwidthHz, 3.e6, path.name)
            self.assertEqual(spectrum.telel > 0, path.suffix == ".ast", path.name)
            self.assertGreater(np.min(spectrum.ydataA[:1024]), 0.)


class Programs(unittest.TestCase):
    ARGUMENTS = {"detect": 6, "vmedian": 2}    # C++ blocks have no Python signature

    def test_programs_call_the_blocks_correctly(self):
        programs = sorted(NSF.glob("*.py"))
        self.assertEqual(len(programs), 39)
        for path in programs:
            tree = ast.parse(path.read_text())
            for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
                function = call.func
                if isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name) \
                        and function.value.id == "dspira":
                    block = getattr(dspira, function.attr)
                    count = self.ARGUMENTS.get(function.attr) or len(inspect.signature(block.__init__).parameters) - 1
                    self.assertEqual(len(call.args), count, f"{path.name} line {call.lineno}: {function.attr}")

    def test_detector_gets_vectors_it_can_hold(self):
        count = 0
        for path in sorted(NSF.glob("*.py")):
            tree = ast.parse(path.read_text())
            settings = configparser.ConfigParser()
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and getattr(node.targets[-1], "id", "") == "ObsName":
                    settings.read(NSF / (node.value.value + ".conf"))
            fftsize = settings.getint("main", "fftsize", fallback=1024)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "detect":
                    length = eval(ast.unparse(node.args[0]), {"fftsize": fftsize, "min": min})
                    self.assertIn(length, (1024, 2048), path.name)
                    count += 1
        self.assertEqual(count, 25)

    def test_settings_files_exist(self):
        for path in sorted(NSF.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Assign) and getattr(node.targets[-1], "id", "") == "ObsName":
                    for suffix in (".conf", ".not"):
                        self.assertTrue((NSF / (node.value.value + suffix)).is_file(), f"{path.name} needs {node.value.value}{suffix}")


if __name__ == "__main__":
    unittest.main()
