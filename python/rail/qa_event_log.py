#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

from gnuradio import gr, gr_unittest
from gnuradio.rail import event_log

from qa_helpers import BANDWIDTH, VLEN, RunInScratchFolder, read_log, tagged_events


class qa_event_log(RunInScratchFolder):

    def log_events(self, block, events):
        flowgraph = gr.top_block()
        flowgraph.connect(tagged_events(events), block)
        flowgraph.run()

    def test_events_that_arrive_together_are_all_logged(self):
        # the clock can also step back a little between two events
        times = .5, .5 - 2e-9, .5 + 1e-9
        self.log_events(event_log("", "test", VLEN, BANDWIDTH),
                        [{"PEAK": i + 1., "RMS": .1, "MJD": 60000. + time, "UTC": time} for i, time in enumerate(times)])
        self.assertEqual([float(row[6]) for row in read_log()], [1., 2., 3.])


if __name__ == '__main__':
    gr_unittest.run(qa_event_log)
