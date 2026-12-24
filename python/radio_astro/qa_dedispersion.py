# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the dedispersion block. Each frame holds nt spectra of vec_length channels."""
from pathlib import Path
import unittest

import numpy as np
import yaml
from gnuradio import blocks, gr, radio_astro

ROOT = Path(__file__).resolve().parents[2]
DISPERSION = 4148808.    # ms MHz^2 for DM 1


def dedisperse(frames, dm, f_obs=1000., bw=200., t_int=1.):
    """Send frames (frame, time, channel) through the block; return (frame, time)."""
    _, nt, channels = frames.shape
    flowgraph = gr.top_block()
    sink = blocks.vector_sink_f(nt)
    block = radio_astro.dedispersion(channels, dm, f_obs, bw, t_int, nt)
    flowgraph.connect(blocks.vector_source_f(frames.ravel().tolist(), False, nt * channels), block, sink)
    flowgraph.run()
    return np.array(sink.data()).reshape(-1, nt)


class Dedispersion(unittest.TestCase):
    def test_no_dispersion_sums_the_channels_of_each_frame(self):
        frames = np.arange(48, dtype=np.float32).reshape(4, 3, 4)
        np.testing.assert_allclose(dedisperse(frames, 0.), frames.sum(axis=2))

    def test_known_shifts(self):
        frames = np.array([[[0, 10], [0, 20], [0, 30]]], dtype=np.float32)
        np.testing.assert_allclose(dedisperse(frames, 1.), [[30, 10, 20]])
        np.testing.assert_allclose(dedisperse(frames, 8.), [[20, 30, 10]])

    def test_dispersed_pulse_is_lined_up(self):
        nt, channels, f_obs, bw, dm = 256, 64, 1400., 100., 30.
        frequency = f_obs - bw / 2 + bw * np.arange(channels) / channels
        delay = np.round(DISPERSION * dm * (1 / frequency[0] ** 2 - 1 / frequency ** 2)).astype(int)
        frames = np.zeros((1, nt, channels), np.float32)
        frames[0, (200 - delay) % nt, np.arange(channels)] = 1.
        output = dedisperse(frames, dm, f_obs, bw)[0]
        self.assertEqual((int(output.argmax()), output.max()), (200, channels))
        self.assertLess(dedisperse(frames, 0., f_obs, bw).max(), channels / 2)

    def test_time_per_spectrum_must_be_positive(self):
        for t_int in (0., -1.):
            with self.assertRaises(ValueError):
                radio_astro.dedispersion(64, 30., 1400., 100., t_int, 256)

    def test_companion_definition(self):
        definition = yaml.safe_load((ROOT / "grc/radio_astro_dedispersion.block.yml").read_text())
        self.assertEqual(definition["id"], "radio_astro_dedispersion")    # saved graphs use this name
        self.assertEqual(definition["templates"]["imports"], "from gnuradio import radio_astro")
        self.assertEqual(definition["templates"]["make"],
                         "radio_astro.dedispersion(${vec_length}, ${dms}, ${f_obs}, ${bw}, ${t_int}, ${nt})")


if __name__ == "__main__":
    unittest.main()
