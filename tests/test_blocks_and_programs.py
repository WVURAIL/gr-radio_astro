# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the blocks and programs."""
import ast
import configparser
import datetime
import glob
import inspect
import os
from pathlib import Path
import tempfile
import time
import unittest

import numpy as np
import pmt
from gnuradio import blocks, gr, lightwork
from gnuradio.lightwork import angles, radioastronomy
from gnuradio.lightwork.mjd import datetime_to_mjd, mjd_to_datetime

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = ROOT / "programs"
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
        for block in (lightwork.vmedian, lightwork.ra_vmedian):
            for n in (3, 4, 6):
                with self.subTest(block=block.__name__, n=n):
                    output, _ = run_vectors(block(VLEN, n), self.data)
                    np.testing.assert_allclose(output, trimmed_mean(self.data, n), rtol=1e-5)

    def test_median_of_long_vectors(self):
        for length in (4096, 16384):
            with self.subTest(length=length):
                data = np.random.default_rng(4).normal(10., 1., (8, length)).astype(np.float32)
                output, _ = run_vectors(lightwork.vmedian(length, 4), data)
                np.testing.assert_allclose(output, trimmed_mean(data, 4), rtol=1e-5)

    def test_unsupported_lengths_are_refused(self):
        for length in (16, 32768):
            with self.assertRaises(ValueError):
                lightwork.detect(length, 6., FREQUENCY, BANDWIDTH, 0., 2)
            with self.assertRaises(ValueError):
                lightwork.vmedian(length, 4)

    def test_median_removes_a_spike(self):
        self.data[1, 5] = 1.e4
        output, _ = run_vectors(lightwork.vmedian(VLEN, 4), self.data)
        self.assertLess(output[0, 5], 20.)

    def test_average(self):
        output, _ = run_vectors(lightwork.ra_vave(VLEN, 6), self.data)
        np.testing.assert_allclose(output, self.data.reshape(8, 6, VLEN).mean(axis=1), rtol=1e-5)


class TimedSource(gr.sync_block):
    """Send one vector at a time at the pace of a receiver, and note when each one was complete."""

    def __init__(self, data, rate):
        gr.sync_block.__init__(self, "timed_source", None, [(np.complex64, data.shape[1])])
        self.data, self.period, self.sent = data, data.shape[1] / rate, []
        self.set_max_noutput_items(1)

    def work(self, input_items, output_items):
        if len(self.sent) == len(self.data):
            return -1
        self.start = self.start if self.sent else time.time()
        time.sleep(max(0., self.start + (len(self.sent) + 1) * self.period - time.time()))
        output_items[0][0] = self.data[len(self.sent)]
        self.sent.append(time.time())
        return 1


class EventDetection(RunInScratchFolder):
    PULSES = ((2100, 1.), (5200, -2.), (10300, 3.j), (13100, -4.j))    # sample number and value, for 256-sample vectors
    STRENGTHS = 1., 2., 3., 4.

    def samples(self, length, pulses=(), vectors=80):
        # The detector finds a pulse about two vectors, or 4000 samples, after it arrives.
        noise = np.random.default_rng(2).normal(0., .05, (vectors * length, 2))
        data = (noise[:, 0] + 1j * noise[:, 1]).astype(np.complex64)
        for sample, value in pulses:
            data[sample] = value
        return data.reshape(-1, length)

    def detector(self, length, nsigma=6., bandwidth=BANDWIDTH):
        block = lightwork.detect(length, nsigma, FREQUENCY, bandwidth, 0., 2)
        block.set_max_noutput_items(1)    # it outputs one event per call, the last one it finds
        return block

    def test_each_event_is_centered_and_has_its_own_tags(self):
        for length in (256, 4096):
            with self.subTest(length=length):
                pulses = [(sample * length // 256, value) for sample, value in self.PULSES]
                before = datetime.datetime.now(datetime.timezone.utc)
                output, sink = run_vectors(self.detector(length), self.samples(length, pulses),
                                           blocks.vector_source_c, blocks.vector_sink_c)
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
        source = TimedSource(self.samples(length, pulses, vectors=120), rate)
        sink = blocks.vector_sink_c(length)
        flowgraph = gr.top_block()
        flowgraph.connect(source, self.detector(length, bandwidth=rate), sink)
        flowgraph.run()
        found = [mjd_to_datetime(pmt.to_python(tag.value)) for tag in sink.tags()
                 if pmt.symbol_to_string(tag.key) == "MJD"]
        self.assertEqual(len(found), len(pulses))
        errors = []
        for event, (sample, _) in zip(found, pulses):
            vector, position = divmod(sample, length)
            arrived = source.sent[vector] - (length - position) / rate
            errors.append(event.replace(tzinfo=datetime.timezone.utc).timestamp() - arrived)
        self.assertLess(abs(np.median(errors)), 1.e-2, errors)

    def test_weak_signals_are_searched_from_the_start(self):
        data = self.samples(256, self.PULSES) * .05
        output, _ = run_vectors(self.detector(256), data, blocks.vector_source_c, blocks.vector_sink_c)
        np.testing.assert_allclose(np.abs(output[1:]).max(axis=1), np.array(self.STRENGTHS) * .05, rtol=1e-4)

    def test_monitoring_passes_the_input_without_event_tags(self):
        detect = self.detector(256)
        detect.set_mode(0)
        data = self.samples(256, self.PULSES)
        output, sink = run_vectors(detect, data, blocks.vector_source_c, blocks.vector_sink_c)
        np.testing.assert_array_equal(output, data)
        self.assertNotIn("PEAK", [pmt.symbol_to_string(tag.key) for tag in sink.tags()])

    def test_events_that_arrive_together_are_all_recorded(self):
        # the clock can also step back a little between two events
        length, tags = 64, []
        data = np.zeros((3, length), np.complex64)
        for i, fraction in enumerate((.5, .5 - 2e-9, .5 + 1e-9)):
            data[i, length // 2] = i + 1.
            for key, value in (("PEAK", i + 1.), ("RMS", .1), ("MJD", 60000. + fraction), ("UTC", fraction)):
                tag = gr.tag_t()
                tag.offset, tag.key, tag.value = i, pmt.intern(key), pmt.from_double(value)
                tags.append(tag)
        source = blocks.vector_source_c(data.ravel().tolist(), False, length, tags)
        sink = lightwork.ra_event_sink("Test.not", length, FREQUENCY, BANDWIDTH, radioastronomy.INTRECORD,
                                    "note", "observer", "telescope", "device", 21., 0., 45.)
        log = lightwork.ra_event_log("", "test", length, BANDWIDTH)
        flowgraph = gr.top_block()
        flowgraph.connect(source, sink)
        flowgraph.connect(source, log)
        flowgraph.run()
        found = []
        for path in glob.glob("../events/*.eve"):
            event = radioastronomy.Spectrum()
            event.read_spec_ast(path)
            self.assertAlmostEqual(np.hypot(event.ydataA, event.ydataB).max(), event.epeak, places=4)
            found.append(event.epeak)
        self.assertEqual(sorted(found), [1., 2., 3.])
        rows = [line for line in open(glob.glob("../eventlog/Event-*.log")[0]) if not line.startswith("#")]
        self.assertEqual(len(rows), 3)

    def test_noise_alone_gives_no_event(self):
        _, sink = run_vectors(self.detector(256, 8.), self.samples(256), blocks.vector_source_c, blocks.vector_sink_c)
        self.assertNotIn("PEAK", [pmt.symbol_to_string(tag.key) for tag in sink.tags()])

    def test_files_and_log_describe_the_same_events(self):
        length = 256
        flowgraph = gr.top_block()
        data = self.samples(length, self.PULSES)
        source = blocks.vector_source_c(data.ravel().tolist(), False, length)
        slowly = blocks.throttle(gr.sizeof_gr_complex * length, 60.)    # file names are in milliseconds
        detect = self.detector(length)
        sink = lightwork.ra_event_sink("Test.not", length, FREQUENCY, BANDWIDTH, radioastronomy.INTRECORD,
                                    "note", "observer", "telescope", "device", 21., 0., 45.)
        log = lightwork.ra_event_log("", "test", length, BANDWIDTH)
        flowgraph.connect(source, slowly, detect, sink)
        flowgraph.connect(detect, log)
        flowgraph.run()
        logs = glob.glob("../eventlog/Event-*.log")
        self.assertEqual(len(logs), 1)
        logged = [line.split() for line in open(logs[0]) if not line.startswith("#")]
        logged = [(float(row[0]), float(row[6])) for row in logged if len(row) == 10]
        files = sorted(glob.glob("../events/*.eve"))
        self.assertEqual((len(files), len(logged)), (4, 4))
        for path, strength, (mjd, peak) in zip(files, self.STRENGTHS, logged):
            event = radioastronomy.Spectrum()
            event.read_spec_ast(path)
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


class SpectrumBlocks(RunInScratchFolder):
    def sink(self, nave, elevation=45.):
        return lightwork.ra_ascii_sink("Test.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., elevation,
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

    def test_new_average_length_starts_a_new_average(self):
        sink = self.sink(8)
        sink.work([np.full((3, VLEN), 5., np.float32)], [np.zeros(3, np.float32)])
        sink.set_nave(2)
        sink.work([np.ones((2, VLEN), np.float32)], [np.zeros(2, np.float32)])
        saved = radioastronomy.Spectrum()
        saved.read_spec_ast(glob.glob("../data/*.ast")[0])
        np.testing.assert_allclose(saved.ydataA[:VLEN], 2.)
        self.assertEqual(saved.nave, 2)

    def test_ground_spectra_are_saved_as_hot(self):
        sink = self.sink(2, elevation=-90.)
        sink.work([np.ones((2, VLEN), np.float32)], [np.zeros(2, np.float32)])
        self.assertEqual(len(glob.glob("../data/*.hot")), 1)

    def test_calibration_in_kelvins(self):
        block = lightwork.ra_integrate("Test.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., 90.,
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

    def test_sky_positions_can_be_calculated(self):
        self.assertTrue(radioastronomy.ephemOK, "install python3-ephem")

    def test_example_spectra_can_be_read(self):
        files = sorted((PROGRAMS / "example-spectra").glob("*.*"))
        self.assertEqual(len(files), 17)
        for path in files:
            spectrum = radioastronomy.Spectrum()
            spectrum.read_spec_ast(str(path))
            self.assertEqual(spectrum.nChan, 1024, path.name)
            self.assertEqual(spectrum.bandwidthHz, 3.e6, path.name)
            self.assertEqual(spectrum.telel > 0, path.suffix == ".ast", path.name)
            self.assertGreater(np.min(spectrum.ydataA[:1024]), 0.)


class Angles(unittest.TestCase):
    def test_small_negative_angles_keep_their_sign(self):
        for text, degrees in (("-00:30:00", -.5), ("00:30:00", .5), ("-79:30:00", -79.5), ("-118.25", -118.25)):
            self.assertAlmostEqual(angles.str2deci(text), degrees)
            self.assertAlmostEqual(angles.str2deci(angles.fmt_angle(degrees, s1=":", s2=":")), degrees)


class Programs(unittest.TestCase):
    ARGUMENTS = {"detect": 6, "vmedian": 2}    # C++ blocks have no Python signature

    def test_programs_call_the_blocks_correctly(self):
        programs = sorted(PROGRAMS.glob("*.py"))
        self.assertEqual(len(programs), 40)
        for path in programs:
            tree = ast.parse(path.read_text())
            for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
                function = call.func
                if isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name) \
                        and function.value.id == "lightwork":
                    block = getattr(lightwork, function.attr)
                    count = self.ARGUMENTS.get(function.attr) or len(inspect.signature(block.__init__).parameters) - 1
                    self.assertEqual(len(call.args), count, f"{path.name} line {call.lineno}: {function.attr}")

    def test_typed_settings_reach_the_files(self):
        setters = {"ra_ascii_sink": {"Frequency": "set_frequency", "Bandwidth": "set_bandwidth", "observer": "set_observers"},
                   "ra_integrate": {"Frequency": "set_frequency", "Bandwidth": "set_bandwidth", "observer": "set_observers"},
                   "ra_event_sink": {"Frequency": "set_frequency", "Bandwidth": "set_sample_rate", "observer": "set_observer"}}
        for path in sorted(PROGRAMS.glob("Nsf*.py")):
            if path.stem in ("NsfPing", "NsfSdrplayTest80"):    # tests with fixed settings
                continue
            tree = ast.parse(path.read_text())
            functions = {}    # some programs have both set_observer and set_Observer
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions[node.name.lower()] = functions.get(node.name.lower(), "") + ast.unparse(node).lower()
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) \
                        and getattr(node.value.func, "attr", "") in setters:
                    block = ast.unparse(node.targets[0])
                    for variable, setter in setters[node.value.func.attr].items():
                        self.assertIn(f"{block}.{setter}(self.{variable})".lower(), functions["set_" + variable.lower()],
                                      f"{path.name}: {node.value.func.attr} keeps the old {variable}")

    def test_programs_run_on_any_number_of_cores(self):
        for path in sorted(PROGRAMS.glob("*.py")):
            self.assertNotIn("set_processor_affinity", path.read_text(), path.name)

    def test_noise_does_not_trigger_events(self):
        for path in sorted(PROGRAMS.glob("*.conf")):
            settings = configparser.ConfigParser()
            settings.read(path)
            for name in ("nsigma", "nsimga"):    # some programs use the second spelling
                self.assertGreaterEqual(settings.getfloat("main", name, fallback=5.), 5., path.name)

    def test_settings_files_exist(self):
        for path in sorted(PROGRAMS.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Assign) and getattr(node.targets[-1], "id", "") == "ObsName":
                    for suffix in (".conf", ".not"):
                        self.assertTrue((PROGRAMS / (node.value.value + suffix)).is_file(), f"{path.name} needs {node.value.value}{suffix}")


if __name__ == "__main__":
    unittest.main()
