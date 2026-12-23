# Blocks

GNU Radio Companion lists these blocks under **RAIL**. Double-click a block and open its documentation tab for its settings.

| Block | Name in Python | What it does |
| --- | --- | --- |
| **Averaging** | | |
| Integration | `integration` | Averages each group of spectra into one |
| Vector Moving Average | `vector_moving_average` | Average of the latest spectra. It can be reset |
| Vector Median | `vmedian` | Median of 3 or 4 spectra. With more, it drops the highest and lowest value and averages the rest. Written in C++ |
| Running Standard Deviation | `running_norm_std` | Standard deviation of each channel over the latest spectra |
| **Calibration** | | |
| System Temperature Calibration | `systemp_calibration` | Calibrates spectra to kelvins from a hot load and the cold sky, and can save a spectrum |
| Calibrated Integration | `calibrated_integration` | Averages spectra, keeps hot, cold and reference spectra, and calibrates to kelvins. A new frequency, bandwidth, gain or pointing starts a new average |
| **Detection** | | |
| Event Detect | `detect` | Finds samples that stand out from the noise and outputs the samples around each one. Written in C++ |
| Comparator | `comparator` | Gives 1 while a signal is above a level, and 0 otherwise |
| **Math** | | |
| Correlate | `correlate` | Multiplies each pair of inputs, for an interferometer |
| Power Spectrum | `power_spectrum` | Power spectrum of each vector of samples |
| **Pulsars** | | |
| Dedispersion | `dedispersion` | Lines up the channels of a dispersed pulse and adds them, for one dispersion measure (DM). Written in C++ |
| Dedispersion Search | `dedisperse_search` | The same for a list of DMs |
| Pulse Detection | `pulse_detection` | Compares the pulses with the noise for each DM, and passes on the best one if it is above a threshold |
| Pulse Signal to Noise | `pulse_snr` | Signal-to-noise ratio of the pulses |
| Periodic Pulse Detection | `periodic_detection` | Searches the Fourier transform for a pulsar with a known pulse rate |
| Spectral Pulse Detection | `spectral_detection` | Searches the Fourier transform for a pulsar with an unknown pulse rate |
| **Recording** | | |
| ASCII Spectrum Sink | `ascii_sink` | Saves averaged spectra as text files, with the observer, telescope and pointing |
| Event Sink | `event_sink` | Saves the events of `detect` as text files |
| Event Log | `event_log` | Writes a log of the events |
| CSV File Sink | `csv_filesink` | Saves spectra as CSV files |
| HDF5 Sink | `hdf5_sink` | Records spectra in one HDF5 file. Each start replaces an earlier file with the same name |
| Triggered Save CSV | `triggered_save_csv` | Saves a stretch of samples as a CSV file when its trigger input is 1 |
| Chart Recorder | `chart_recorder` | Keeps the latest values of a signal for a strip chart, and can save them |
| PNG Print Spectrum | `png_print_spectrum` | Saves a plot of a spectrum as a PNG file |

**Event Detect** sends each event on in an output vector of its own. After an event it waits for one vector length before it looks for the next.
If a receiver starts with zeros, it takes their duration as the receiver's delay and subtracts it from all event times.

**Correlate** puts the products of all pairs of inputs in one long output vector. For three inputs the order is (0,0), (0,1), (0,2), (1,1), (1,2), (2,2). Each product is the first input times the complex conjugate of the second.

**Dedispersion Search** and the detection blocks after it work on frames: 750 spectra of 400 channels, unless you change it. The flowgraphs in [examples/transient](../examples/transient/) show how to connect them.

Keep each flowgraph that records in a folder of its own. **ASCII Spectrum Sink**, **Event Sink** and **Event Log** save in `../data`, `../events` and `../eventlog`, next to that folder.

**CSV File Sink** and **HDF5 Sink** record only while their Save setting is True, and new ones start with False.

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
| `ra_vave` | `integration` | They did the same, but the count must be a whole number: `4`, not `4.0`. `set_decimate` is now `set_n_integrations` |
| `ra_vmedian` | `vmedian` | They did the same, but `vmedian` needs 32 to 16,384 channels and the count must be a whole number. `set_decimate` is now `set_mode` |

Flowgraphs with the old names still open. Companion shows these blocks with "(old name)", in the **Deprecated** group.
To change a flowgraph to the new names, replace each block with the new one.
If gr-radio_astro is installed as well, Companion uses its blocks for the old names. The exception is gr-radio_astro in `/usr` with gr-rail in `/usr/local`: then Companion uses the blocks of gr-rail.

If your own programs use the helper modules, check these too:

- `jdutil` is now `mjd`. It has only `datetime_to_mjd` and `mjd_to_datetime`.
- `lst` of a `Spectrum` is always in degrees. In gr-radio_astro it is in hours after a file is read, and in degrees after `azel2radec`.
