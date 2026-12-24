#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
"""The names that seven blocks had before 2026. Programs made with them keep working."""

from .ascii_sink import ascii_sink as ra_ascii_sink
from .calibrated_integration import calibrated_integration as ra_integrate
from .event_log import event_log as ra_event_log
from .event_sink import event_sink as ra_event_sink
from .integration import integration
from .power_spectrum import power_spectrum as powerSpectrum
from .radio_astro_python import vmedian


class ra_vave(integration):
    """Old name of integration. The count can also be 4.0, as a slider gives it."""

    def __init__(self, vlen, vdecimate):
        integration.__init__(self, vlen, int(vdecimate))

    def set_decimate(self, decimate):
        self.set_n_integrations(int(decimate))


class ra_vmedian(vmedian):
    """Old name of vmedian. The count can also be 4.0, as a slider gives it."""

    def __init__(self, vlen, vdecimate):
        vmedian.__init__(self, vlen, int(vdecimate))

    def set_decimate(self, decimate):
        self.set_mode(int(decimate))
