#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
"""Write recordings without replacing an earlier one."""

from datetime import datetime, timedelta
import os

import numpy as np


def create_file(prefix, ending, mode="x"):
    """Open a new file called prefix + date and time + ending.

    A missing folder is made, and "~" is the home folder. A "/" in the ending comes from a place
    or a note that someone typed and becomes "-". If the name is already taken, the time moves on
    by a microsecond.
    """
    prefix = os.path.expanduser(prefix)
    os.makedirs(os.path.dirname(prefix) or ".", exist_ok=True)
    timestamp = datetime.now()
    while True:
        stamp = timestamp.strftime("%Y-%m-%d_%H.%M.%S.%f")
        try:
            return open(prefix + stamp + ending.replace("/", "-"), mode)
        except FileExistsError:
            timestamp += timedelta(microseconds=1)


def channel_frequencies(freq, samp_rate, vec_length):
    """Return the frequency of each channel in Hz, with the center frequency in channel vec_length/2."""
    return freq - samp_rate/2 + np.arange(vec_length)*samp_rate/vec_length


def write_spectrum(prefix, location, azimuth, elevation, frequencies, spectrum):
    """Save frequencies (given in Hz, written in MHz) and signal as two columns; return the file name."""
    with create_file(prefix, f"_{location}_{azimuth}_{elevation}_spectrum.csv") as stream:
        np.savetxt(stream, np.column_stack((frequencies / 1e6, spectrum)),
                   delimiter=",", fmt=("%.6f", "%.7g"))
    return stream.name
