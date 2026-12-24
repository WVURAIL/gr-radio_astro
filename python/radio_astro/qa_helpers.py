# SPDX-License-Identifier: GPL-3.0-or-later
"""Helpers for the tests in this folder. This file is not a test."""
import glob
import os
import tempfile
import time

import numpy as np
import pmt
from gnuradio import blocks, gr, gr_unittest, radio_astro
from gnuradio.radio_astro import radioastronomy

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


def run_streams(block, *inputs, calls=None):
    """Send one array of vectors to each input of a block and return its output vectors.

    calls is the largest number of output vectors in one call, or None for GNU Radio's choice.
    """
    vlen = block.output_signature().sizeof_stream_item(0) // 4
    if calls:
        block.set_max_noutput_items(calls)
    flowgraph = gr.top_block()
    output = blocks.vector_sink_f(vlen)
    for port, data in enumerate(inputs):
        flowgraph.connect(blocks.vector_source_f(data.ravel().tolist(), False, data.shape[1]), (block, port))
    flowgraph.connect(block, output)
    flowgraph.run()
    return np.array(output.data()).reshape(-1, vlen)


def read_file(name):
    """Return the spectrum or event in a file."""
    spectrum = radioastronomy.Spectrum()
    spectrum.read_spec_ast(name)
    return spectrum


def read_log(name="../eventlog/Event-*.log"):
    """Return the lines of the only log with this name, without its header."""
    name, = glob.glob(name)
    with open(name) as log:
        return [line.split() for line in log if not line.startswith("#")]


class RunInScratchFolder(gr_unittest.TestCase):
    """The blocks read notes from ./ and write to ../data, ../events and ../eventlog."""

    def setUp(self):
        self.start = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.mkdir(os.path.join(self.folder.name, "run"))
        os.chdir(os.path.join(self.folder.name, "run"))
        # the notes file holds an earlier bandwidth and frequency
        notes = radioastronomy.Spectrum(nChan=VLEN)
        notes.bandwidthHz = 1.e6
        notes.centerFreqHz = 1400.e6
        notes.write_ascii_file("./", "Test.not")

    def tearDown(self):
        os.chdir(self.start)
        self.folder.cleanup()


class TimedSource(gr.sync_block):
    """Send one vector at a time at the pace of a receiver, and note when each one was complete."""

    def __init__(self, data, period):
        gr.sync_block.__init__(self, "timed_source", None, [(data.dtype.type, data.shape[1])])
        self.data, self.period, self.sent = data, period, []
        self.set_max_noutput_items(1)

    def work(self, input_items, output_items):
        if len(self.sent) == len(self.data):
            return -1
        self.start_time = self.start_time if self.sent else time.time()
        time.sleep(max(0., self.start_time + (len(self.sent) + 1) * self.period - time.time()))
        output_items[0][0] = self.data[len(self.sent)]
        self.sent.append(time.time())
        return 1


def block_folder(name):
    """Put a file where a folder should go. This stops the folder for every user, also for root."""
    with open(name, "w") as stream:
        stream.write("not a folder")


def pulses_in_noise(length, pulses=(), vectors=80):
    """Vectors of noise with short pulses, given as (sample number, value)."""
    # The detector finds a pulse about two vectors, or 4000 samples, after it arrives.
    noise = np.random.default_rng(2).normal(0., .05, (vectors * length, 2))
    data = (noise[:, 0] + 1j * noise[:, 1]).astype(np.complex64)
    for sample, value in pulses:
        data[sample] = value
    return data.reshape(-1, length)


def pulse_trains(heights, nt=200, period=20):
    """Dedispersed time series with a pulse in every period, one for each height, and the same number with noise."""
    time = np.arange(nt) % period - period // 2
    noise = np.random.default_rng(3).normal(10., 1., (2, len(heights), nt))
    signal = noise[0] + np.array(heights)[:, None] * np.exp(-0.5 * (time / 1.5)**2)
    return signal.astype(np.float32), noise[1].astype(np.float32)


def detector(length, nsigma=6., bandwidth=BANDWIDTH):
    """An event detector that gets one vector per call."""
    block = radio_astro.detect(length, nsigma, FREQUENCY, bandwidth, 0., 2)
    block.set_max_noutput_items(1)    # it outputs one event per call, the last one it finds
    return block


def tagged_events(events, length=VLEN):
    """A source of events with the tags that the detector gives them, one dictionary per event."""
    data, tags = np.zeros((len(events), length), np.complex64), []
    for i, event in enumerate(events):
        data[i, length // 2] = event["PEAK"]
        for key, value in event.items():
            tag = gr.tag_t()
            tag.offset, tag.key, tag.value = i, pmt.intern(key), pmt.from_double(value)
            tags.append(tag)
    return blocks.vector_source_c(data.ravel().tolist(), False, length, tags)
