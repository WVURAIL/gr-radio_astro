"""GNU Radio processing blocks for DSPIRA telescope applications."""
from .dspira_python import detect, vmedian
from .chart_recorder import chart_recorder
from .comparator import comparator
from .correlate import correlate
from .csv_filesink import csv_filesink
from .hdf5_sink import hdf5_sink
from .integration import integration
from .png_print_spectrum import png_print_spectrum
from .power_spectrum import powerSpectrum
power_spectrum = powerSpectrum
from .ra_ascii_sink import ra_ascii_sink
from .ra_event_log import ra_event_log
from .ra_event_sink import ra_event_sink
from .ra_integrate import ra_integrate
from .ra_vave import ra_vave
from .ra_vmedian import ra_vmedian
from .running_norm_std import running_norm_std
from .systemp_calibration import systemp_calibration
from .triggered_save_csv import triggered_save_csv
from .vector_moving_average import vector_moving_average

# Keep imports used by older generated programs working.
import sys as _sys
_sys.modules[__name__ + ".powerSpectrum"] = _sys.modules[__name__ + ".power_spectrum"]
