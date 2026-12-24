#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import contextlib
import io
import os
import shutil

from gnuradio import gr, gr_unittest
from gnuradio.radio_astro import event_log

from qa_helpers import BANDWIDTH, VLEN, RunInScratchFolder, block_folder, read_log, tagged_events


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

    def test_log_file_name(self):
        event = {"PEAK": 1., "RMS": .1, "MJD": 60000.5, "UTC": .5}
        self.log_events(event_log("Mine.log", "test", VLEN, BANDWIDTH), [event])
        self.assertEqual(os.listdir("../eventlog"), ["Mine.log"])
        self.log_events(event_log("Mine.log", "test", VLEN, BANDWIDTH), [event])    # goes on with this file
        self.assertEqual(len(read_log("../eventlog/Mine.log")), 2)

    def test_all_tags_are_known(self):
        names = "PEAK", "RMS", "MJD", "UTC", "EVECTOR", "EOFFSET", "VOFFSET", "ENV", "VMJD", "VUTC", "VCOUNT", "NV"
        block, printed = event_log("", "test", VLEN, BANDWIDTH), io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.log_events(block, [dict.fromkeys(names, .5)])
        self.assertNotIn("Unknown", printed.getvalue())
        self.assertEqual(block.get_event_count(), 1)


    def test_log_folder_beside_the_program(self):
        block_folder("../eventlog")    # as for a program in the home folder, which cannot make /home/eventlog
        self.log_events(event_log("Mine.log", "test", VLEN, BANDWIDTH), [{"PEAK": 1., "RMS": .1, "MJD": 60000.5}])
        self.assertEqual(len(read_log("eventlog/Mine.log")), 1)

    def test_events_go_on_if_a_new_log_cannot_be_written(self):
        block = event_log("", "test", VLEN, BANDWIDTH)
        shutil.rmtree("../eventlog")
        block_folder("../eventlog")
        block.lastlogname = ""         # as at midnight, when the next file begins
        self.log_events(block, [{"PEAK": 1., "RMS": .1, "MJD": 60000.5}] * 2)
        self.assertEqual(block.get_event_count(), 2)


if __name__ == '__main__':
    gr_unittest.run(qa_event_log)
