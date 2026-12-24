# DSPIRA flowgraphs

These flowgraphs belong to the lessons of [DSPIRA](https://rail.wvu.edu/dspira/), Digital Signal Processing in Radio Astronomy.
They were made for the summer courses for teachers, which began in 2017.

## Telescope

| Flowgraph | Radio | What it does |
| --- | --- | --- |
| [calibrated-spectrometer](spectrometry/calibrated-spectrometer.grc) | Airspy | Hydrogen spectra in kelvins. The lessons use this one |
| [polyphase-spectrometer](spectrometry/polyphase-spectrometer.grc) | Airspy | Spectra with sharper channels, saved as HDF5 |
| [polyphase-spectrometer-rtl-sdr](spectrometry/polyphase-spectrometer-rtl-sdr.grc) | RTL-SDR | The same |
| [polyphase-spectrometer-pluto](spectrometry/polyphase-spectrometer-pluto.grc) | PlutoSDR | The same |
| [limesdr-polyphase-spectrometer](spectrometry/limesdr-polyphase-spectrometer.grc) | LimeSDR | The same |
| [limesdr-spectrometer-demo](spectrometry/limesdr-spectrometer-demo.grc) | LimeSDR | Compares a polyphase filter with a plain Fourier transform |
| [limesdr-adding](interferometry/limesdr-adding.grc) | LimeSDR with two horns | Adding interferometer, experimental |
| [limesdr-multiplying](interferometry/limesdr-multiplying.grc) | LimeSDR with two horns | Multiplying interferometer, experimental |

LimeSDR receivers need [their own driver](../../docs/receivers.md#limesdr). The PlutoSDR flowgraph needs only GNU Radio.
`bias=1` in **Device Arguments** of the osmocom Source sends power for an amplifier up the antenna cable. Change it to `bias=0` if yours has its own power.
Check the receiver settings and make your own calibration before you keep data.

Data are saved in your home folder. To choose another folder, set `DSPIRA_OUTPUT_DIR` before you start Companion:

```sh
mkdir -p ~/dspira-data
export DSPIRA_OUTPUT_DIR=~/dspira-data
gnuradio-companion
```

## Signal processing

These need no telescope. The FM receivers need an Airspy. The fundamental-frequency filters use a microphone, and the time display a loudspeaker.

| Folder | Flowgraphs |
| --- | --- |
| [signal-basics](signal-basics/) | Signal sources, noise, and time and frequency displays |
| [fourier-analysis](fourier-analysis/) | Fourier series and transforms, convolution, and a wave explorer |
| [filters](filters/) | Finding a fundamental frequency, and a moving average |
| [modulation](modulation/) | Mixing, frequency and amplitude modulation, and [QPSK through a simulated channel](modulation/qpsk-channel.grc) |
| [receivers](receivers/) | FM radio |
| [sampling](sampling/) | Sampling and aliasing |

Open `qpsk-channel.grc` in GNU Radio Companion and press Run. It generates
random bytes, modulates them at 100,000 symbols per second and plots ten samples
per symbol. It needs no radio and saves no capture. Change `cfo` from 50000
to 0 and run it again. The spectrum should move left by 50 kHz. The channel
model still adds its own small frequency offset, noise and clock error.
The constellation shows every sample, including transitions between symbols.
Stop the flowgraph when finished.

`moving-average-comparison.grc` uses the block in `moving-average-block.grc`. Make this block once, from the `gr-radio_astro` folder:

```sh
grcc -u examples/dspira/filters/moving-average-block.grc
```

Then start Companion, or press Reload Blocks if it is open.
