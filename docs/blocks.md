# Blocks

GNU Radio Companion lists these blocks under **RAIL**. Double-click a block and open its documentation tab for its settings.

| Block | What it does |
| --- | --- |
| **Averaging** | |
| `integration` | Averages each group of spectra into one |
| `vector_moving_average` | Average of the latest spectra. It can be reset |
| `vmedian` | Median of 3 or 4 spectra. With more, it drops the highest and lowest value and averages the rest. Written in C++ |
| `running_norm_std` | Standard deviation of each channel over the latest spectra |
| **Calibration** | |
| `systemp_calibration` | Calibrates spectra to kelvins from a hot load and the cold sky, and can save a spectrum |
| `calibrated_integration` | Averages spectra, keeps hot, cold and reference spectra, and calibrates to kelvins |
| **Detection** | |
| `detect` | Finds samples that stand out from the noise and outputs the samples around each one. Written in C++ |
| `comparator` | Gives 1 while a signal is above a level, and 0 otherwise |
| `dedispersion` | Lines up the channels of a dispersed pulse and adds them. Written in C++ |
| **Math** | |
| `correlate` | Multiplies each pair of inputs, for an interferometer |
| `power_spectrum` | Power spectrum of each vector of samples |
| **Recording** | |
| `ascii_sink` | Saves averaged spectra as text files, with the observer, telescope and pointing |
| `event_sink` | Saves the events of `detect` as text files |
| `event_log` | Writes a log of the events |
| `csv_filesink` | Saves spectra as CSV files |
| `hdf5_sink` | Records spectra in one HDF5 file |
| `triggered_save_csv` | Saves a stretch of samples as a CSV file when its trigger input is 1 |
| `chart_recorder` | Keeps the latest values of a signal for a strip chart, and can save them |
| `png_print_spectrum` | Saves a plot of a spectrum as a PNG file |

`detect` sends each event on in an output vector of its own. After an event it waits for one vector length before it looks for the next.
If a receiver starts with zeros, `detect` takes their duration as the receiver's delay and subtracts it from all event times.

`correlate` puts the products of all pairs of inputs in one long output vector. For three inputs the order is (0,0), (0,1), (0,2), (1,1), (1,2), (2,2). Each product is the first input times the complex conjugate of the second.

The helper modules `radioastronomy`, `angles`, `mjd` and `filters` are installed with the blocks. They read and write Glen Langston's files.

## Names in gr-radio_astro

In gr-radio_astro, the IDs of these blocks start with `radio_astro_`. Here they start with `rail_`, the name of the package, as in GNU Radio's own packages.
Seven blocks also have a new name:

| gr-radio_astro | gr-rail | Notes |
| --- | --- | --- |
| `powerSpectrum` | `power_spectrum` | |
| `ra_ascii_sink` | `ascii_sink` | |
| `ra_event_sink` | `event_sink` | |
| `ra_event_log` | `event_log` | |
| `ra_integrate` | `calibrated_integration` | |
| `ra_vave` | `integration` | They did the same. `set_decimate` is now `set_n_integrations` |
| `ra_vmedian` | `vmedian` | They did the same. `set_decimate` is now `set_mode` |

Flowgraphs with the old names still open. Companion shows these blocks with "(old name)", in the **Deprecated** group.
To change a flowgraph to the new names, replace each block with the new one.
If gr-radio_astro is installed as well, Companion uses its blocks for the old names.
