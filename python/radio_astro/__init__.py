#
# Copyright 2008,2009 Free Software Foundation, Inc.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

# The presence of this file turns this directory into a Python package

'''
GNU Radio blocks for radio astronomy from the WVU Radio Astronomy
Instrumentation Laboratory.
'''
import os

# import pybind11 generated symbols into the radio_astro namespace
try:
    # this might fail if the module is python-only
    from .radio_astro_python import *
except ModuleNotFoundError:
    pass

# import any pure python here
#

from .ascii_sink import ascii_sink
from .calibrated_integration import calibrated_integration
from .chart_recorder import chart_recorder
from .comparator import comparator
from .correlate import correlate
from .csv_filesink import csv_filesink
from .dedisperse_search import dedisperse_search
from .event_log import event_log
from .event_sink import event_sink
from .hdf5_sink import hdf5_sink
from .integration import integration
from .periodic_detection import periodic_detection
from .png_print_spectrum import png_print_spectrum
from .power_spectrum import power_spectrum
from .pulse_detection import pulse_detection
from .pulse_snr import pulse_snr
from .running_norm_std import running_norm_std
from .spectral_detection import spectral_detection
from .systemp_calibration import systemp_calibration
from .triggered_save_csv import triggered_save_csv
from .vector_moving_average import vector_moving_average

# Programs made before 2026 use these names
from .old_names import (powerSpectrum, ra_ascii_sink, ra_event_log, ra_event_sink,
                        ra_integrate, ra_vave, ra_vmedian)
