#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2020 DSPIRA.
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

from pathlib import Path

import numpy as np
import yaml
from gnuradio import blocks, gr, gr_unittest
from gnuradio.radio_astro import correlate
from mako.template import Template


class qa_correlate(gr_unittest.TestCase):
    def test_multiple_spectra_in_one_call(self):
        block = correlate(2, 2)
        inputs = [np.array([[1 + 1j, 2], [3, 4j]], dtype=np.complex64),
                  np.array([[2, 1j], [5j, 2]], dtype=np.complex64)]
        output = np.empty((2, 6), dtype=np.complex64)
        self.assertEqual(block.work(inputs, [output]), 2)
        np.testing.assert_array_equal(output, [[2, 4, 2+2j, -2j, 4, 1],
                                               [9, 16, -15j, 8j, 25, 4]])

    def test_distinct_rows_in_flowgraph(self):
        block = correlate(2, 2)
        first = blocks.vector_source_c([1+1j, 2, 3, 4j], False, 2)
        second = blocks.vector_source_c([2, 1j, 5j, 2], False, 2)
        sink = blocks.vector_sink_c(6)
        tb = gr.top_block()
        tb.connect(first, (block, 0))
        tb.connect(second, (block, 1))
        tb.connect(block, sink)
        tb.run()
        expected = [2, 4, 2+2j, -2j, 4, 1, 9, 16, -15j, 8j, 25, 4]
        self.assertComplexTuplesAlmostEqual(expected, sink.data())

    def test_output_capacity(self):
        block = correlate(2, 2)
        inputs = [np.asarray([[1, 2], [9, 9]], dtype=np.complex64),
                  np.asarray([[3, 4], [9, 9]], dtype=np.complex64)]
        output = np.zeros((1, 6), dtype=np.complex64)
        self.assertEqual(block.work(inputs, [output]), 1)
        np.testing.assert_array_equal(output, [[1, 4, 3, 8, 9, 16]])

    def test_grc_parameters_and_ports_match_block(self):
        path = Path(__file__).resolve().parents[2] / 'grc/radio_astro_correlate.block.yml'
        spec = yaml.safe_load(path.read_text())

        def render(template):
            return Template(template).render(n_inputs=3, vec_length=4)

        self.assertEqual(render(spec['templates']['make']), 'radio_astro.correlate(3, 4)')
        self.assertEqual(int(render(spec['inputs'][0]['multiplicity'])), 3)
        self.assertEqual(int(render(spec['inputs'][0]['vlen'])), 4)
        self.assertEqual(int(render(spec['outputs'][0]['vlen'])), 24)
        block = correlate(3, 4)
        self.assertEqual(len(block.in_sig().port_types(3)), 3)
        self.assertEqual(block.out_sig().port_types(1)[0].itemsize, 24 * 8)


if __name__ == '__main__':
    gr_unittest.run(qa_correlate)
