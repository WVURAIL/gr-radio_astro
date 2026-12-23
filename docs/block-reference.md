# DSPIRA blocks

DSPIRA software installs 20 blocks. These twelve are for the classroom applications:

- `chart_recorder`, `comparator`, and `correlate`
- `csv_filesink`, `hdf5_sink`, and `integration`
- `png_print_spectrum`, `powerSpectrum`, and `running_norm_std`
- `systemp_calibration`, `triggered_save_csv`, and `vector_moving_average`

Nine are used by the current applications. The chart recorder, correlator, and
power-spectrum helper are retained classroom components. The original copyright
and license notices accompany the processing code.

Glen Langston wrote the other eight, which the [NSF programs](../applications/nsf/) use:

| Block | What it does |
| --- | --- |
| `vmedian` | Takes the median of 3 or 4 spectra. With more, it drops the highest and lowest value and averages the rest. Written in C++. |
| `ra_vmedian` | The same in Python |
| `ra_vave` | Averages a number of spectra |
| `ra_integrate` | Averages spectra, keeps hot, cold and reference spectra, and calibrates to kelvins |
| `ra_ascii_sink` | Saves spectra as text files |
| `detect` | Finds samples that stand out from the noise and outputs the samples around each one. Written in C++. |
| `ra_event_sink` | Saves events as text files |
| `ra_event_log` | Writes a log of the events |

`detect` outputs at most one event for each batch of samples that GNU Radio passes to it, so of several events within a few milliseconds it may keep only the last.

The two C++ blocks are compiled when you install the package.
The helper modules `radioastronomy`, `angles`, `mjd` and `filters` are installed with them.

## Spectrum batches

`integration` takes the channel-by-channel mean of each nonoverlapping group
of input spectra. With two spectra per group, the four single-channel values
1, 3, 5 and 7 produce the two means 2 and 6.

`correlate` computes `x[i] * conj(x[j])` for each channel and pair of input
streams with `i <= j`. Each output vector contains one spectrum for each pair.
For three streams the order is (0,0), (0,1), (0,2), (1,1), (1,2), (2,2).
The result for a given spectrum is independent of the scheduler's batch size.

The [historical signal sources](../reference/signal-sources/) illustrate
sample indexing in a simpler setting. They are separate from the installed blocks.

## Existing flowgraphs

The GRC block identifiers still begin with `radio_astro_` so saved flowgraphs
can open without an identifier conversion. The blocks appear under **DSPIRA**
and generate imports from `gnuradio.dspira`.

The older `gr-radio_astro` package can stay installed. Its programs import
`gnuradio.radio_astro` and keep working. Both packages use the same block
definition files, so Companion shows the blocks of the package installed last:

- To switch to the blocks of this package, run `sudo cmake --install build` again.
  Do this also after uninstalling `gr-radio_astro`, which removes the shared files.
- If Companion still shows the other blocks, delete its cache, `~/.cache/grc_gnuradio`
  (on Ubuntu 26.04, `~/.cache/gnuradio/grc`), and start it again.

Reopen and regenerate older `.grc` files after installing DSPIRA software.
Previously generated Python scripts retain their old imports; do not assume
those scripts update when the block package changes. Historical environments
can continue using their matching tagged releases.

If GNU Radio cannot import `dspira`, use the same Python interpreter for CMake
and GNU Radio. Read CMake's install output to locate the installed package.
A custom installation prefix must be on that interpreter's `PYTHONPATH`.

## Pulsar and fast radio burst search

The dedispersion block and the pulsar notebooks are in
[transient-search](https://github.com/WVURAIL/transient-search).
Two of its bench graphs use the HDF5 recorder from this package.

## File names and compatibility

Python files use lowercase names with underscores, including `power_spectrum.py`.
Both `dspira.power_spectrum` and the existing `dspira.powerSpectrum` entry point work.
The old `gnuradio.dspira.powerSpectrum` module import remains available.

Saved GRC block identifiers remain unchanged, including `radio_astro_powerSpectrum`.
CMake installs that definition under its original filename to replace older installations without duplicate blocks.
