# Blocks

Glen Langston wrote these eight blocks. They appear in GNU Radio Companion under **LightWork**.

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

The helper modules `radioastronomy`, `angles`, `mjd` and `filters` are installed with them.

## Other packages on the same computer

`gr-radio_astro` can stay installed. Its programs import `gnuradio.radio_astro` and keep working.
Both packages use the same block definition files, so Companion shows the blocks of the package installed last:

- To switch to the blocks of this package, run `sudo cmake --install build` again. Do this also after uninstalling `gr-radio_astro`, which removes the shared files.
- If Companion still shows the other blocks, delete its cache, `~/.cache/grc_gnuradio` (on Ubuntu 26.04, `~/.cache/gnuradio/grc`), and start it again.

Flowgraphs made with `gr-radio_astro` open here, because the block IDs are the same. Generate them again to use the blocks of this package.

`dspira-software` has other blocks, so nothing is shared with it.
