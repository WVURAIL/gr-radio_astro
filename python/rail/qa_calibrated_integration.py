#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import numpy as np
from gnuradio import gr_unittest
from gnuradio.rail import calibrated_integration, radioastronomy

from qa_helpers import BANDWIDTH, FREQUENCY, VLEN, RunInScratchFolder


class qa_calibrated_integration(RunInScratchFolder):

    def make_block(self):
        return calibrated_integration("Test.not", "observer", VLEN, FREQUENCY, BANDWIDTH, 180., 90.,
                                      radioastronomy.INTWAIT, radioastronomy.OBSSURVEY, 4,
                                      radioastronomy.UNITCOUNTS, 300., 10.)

    def feed(self, block, level, count=30):
        """Send spectra of one level, one at a time, and return the five outputs for the last one."""
        for _ in range(count):
            out = [np.zeros((1, VLEN), np.float32) for _ in range(5)]
            self.assertEqual(block.work([np.full((1, VLEN), level, np.float32)], out), 1)
        return [spectrum[0] for spectrum in out]

    def test_calibration_in_kelvins(self):
        # a receiver at 90 K with a gain of 0.01 counts per kelvin
        block = self.make_block()
        block.set_elevation(-90.)
        block.set_obstype(radioastronomy.OBSHOT)
        self.feed(block, 3.9, 1)    # the average starts from the last spectrum before recording
        block.set_inttype(radioastronomy.INTRECORD)
        latest, average, hot, _, _ = self.feed(block, 3.9)
        for spectrum in (latest, average, hot):
            np.testing.assert_allclose(spectrum, 3.9, rtol=1e-5)
        block.set_inttype(radioastronomy.INTWAIT)
        self.feed(block, 1.0, 1)
        block.set_elevation(90.)
        block.set_obstype(radioastronomy.OBSCOLD)
        block.set_inttype(radioastronomy.INTRECORD)
        np.testing.assert_allclose(self.feed(block, 1.0)[3], 1.0, rtol=1e-5)
        block.set_obstype(radioastronomy.OBSSURVEY)
        block.set_units(radioastronomy.UNITKELVIN)
        self.assertIn("elvin", radioastronomy.unitlabels[2])
        np.testing.assert_allclose(self.feed(block, 1.0)[1], 100., rtol=1e-3)


if __name__ == '__main__':
    gr_unittest.run(qa_calibrated_integration)
