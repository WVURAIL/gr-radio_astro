# Pulse search

Andrew Dyck made these flowgraphs in 2019 to look for pulsars and fast radio bursts. They search simulated data, so you need no receiver.
They are experimental: the search is not tested on a real pulsar.

Space spreads a pulse out in time: its low frequencies arrive last. The dispersion measure (DM) says by how much.
The flowgraphs undo this delay for several DMs and look for the one that gives the sharpest pulses.

Open a flowgraph in GNU Radio Companion and press Run:

| Flowgraph | What it does | What you see |
| --- | --- | --- |
| [dual-stream-detection.grc](dual-stream-detection.grc) | The whole search. It compares the signal with a noise recording | Prints `PULSAR DETECTED`. The plot *Best DM* has a pulse every 5 ms |
| [pipeline-comparison.grc](pipeline-comparison.grc) | The same search, next to a result saved from the first notebook | The same, with pulses in both plots |
| [full-detection-flowgraph.grc](full-detection-flowgraph.grc) | Signal-to-noise ratio at one DM, with noise recorded before | A ratio of about 3.75 at DM 20, too low for a detection |
| [pulsar-file-detection.grc](pulsar-file-detection.grc) | Search for a pulsar with a known pulse rate, DM 1 to 200 | Prints `NO PULSAR DETECTED`, because the pulses are at DM 600 |
| [noise-collection.grc](noise-collection.grc) | Records dedispersed noise in an HDF5 file | A file `noise_<date>_<time>.h5` in your home folder |
| [spectrometer-bench.grc](spectrometer-bench.grc) | The spectrometer alone | The spectrum of the signal |

[legacy_bench.py](legacy_bench.py) is a program from 2019 that does the search at DM 20. Start it with `python3 legacy_bench.py`. It also plots a ratio of about 3.75.

`pulsar-file-detection.grc` has a second search, for an unknown pulse rate. It is disabled. To use it, enable the gray blocks and disable **Periodic Pulse Detection** and its plot.

To save the recordings in another folder, set `DSPIRA_OUTPUT_DIR` as for the [DSPIRA flowgraphs](../dspira/README.md#telescope).

## Data

The files in [data](data/) have no headers. A frame is 150 ms: 750 spectra of 400 channels.

| File | What it holds |
| --- | --- |
| [signal-int16.bin](data/signal-int16.bin) | Simulated pulses with noise: 1400 MHz center frequency, 10 MHz bandwidth, 5 ms period. Complex samples, 16-bit integers |
| [noise-int16.bin](data/noise-int16.bin) | Noise alone, in the same format |
| [correlation.bin](data/correlation.bin) | The notebook's result for one frame, 32-bit floats |
| [noise-dedispersed-dm20.bin](data/noise-dedispersed-dm20.bin) | One frame of `noise-int16.bin`, dedispersed at DM 20 with `noise-collection.grc`. 32-bit floats |

The pulses are strongest near DM 600, although the first name of the signal file said 60.

The notebooks that made the data, with notes and figures, are in [transient-search](https://github.com/WVURAIL/gr-transient/tree/transient-search).

## Differences from 2019

The [original flowgraphs](https://github.com/WVURAIL/gr-transient) are for GNU Radio 3.7 and use blocks of their own. Those blocks are now [Dedispersion Search and four blocks that detect pulses](../../docs/blocks.md) in gr-rail.
Their results are the same as in 2019, except in these cases:

- The C++ block `dedispersed` put some samples in the wrong place at the start of each frame.
- `Period_Pulse_detection` started some sections of the Fourier transform in the wrong place when their lengths were not equal.
- The detection blocks stopped with an error when a frame had no peaks. Now this counts as no detection.

The flowgraphs changed in these places:

- `full-detection-flowgraph.grc` read a signal file as its noise. It now reads recorded noise.
- `spectrometer-bench.grc` lacked the delay for the fourth part of its filter, and its plot was off scale.
- The plots have titles and the right time scale. Blocks and settings that did nothing are gone.
