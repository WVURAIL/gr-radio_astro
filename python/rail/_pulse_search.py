#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2019 Andrew Dyck.
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""Calculations that the pulse and pulsar detection blocks share."""

import numpy as np


def matched_filter(width, sigma):
    """Return a Gaussian of width samples, with the standard deviation sigma in samples."""
    if width < 2 or sigma <= 0:
        raise ValueError("width must be 2 or more, and sigma more than 0")
    return np.exp(-0.5 * (np.arange(-(width // 2), width // 2) / sigma)**2)


def peaks(x, level):
    """Return the samples above the level and above the two samples on each side."""
    found = x > level
    for k in (-2, -1, 1, 2):
        found &= x > np.roll(x, k)
    found[-1] = False
    return x[found]


def snr(signal, noise, pulse):
    """Return the signal-to-noise ratio of the pulses in one time series, after a matched filter.

    It is the mean height of the peaks above the noise, in standard deviations of the noise.
    It is 0 if the noise never changes, for example because its input is not connected.
    """
    if noise.min() == noise.max():
        return 0.
    signal = np.convolve(signal, pulse, mode="same")
    noise = np.convolve(noise, pulse, mode="valid")
    found = peaks(signal, signal.mean())
    return (found.mean() - noise.mean()) / noise.std() if len(found) else 0.


def spectrum(x):
    """Return the magnitude of the Fourier transform of each row, with its ends tapered to zero."""
    nt = x.shape[1]
    n = np.arange(int(0.003 * (nt - 1)) + 1)
    taper = 0.5 * (1 - np.cos(2 * np.pi * n / (0.006 * (nt - 1))))
    window = np.ones(nt)
    window[:len(n)] = taper
    window[-len(n):] = taper[::-1]
    return np.abs(window * np.fft.fft(x, axis=1))
