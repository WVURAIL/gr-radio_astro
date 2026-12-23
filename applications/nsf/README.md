# NSF programs

Glen Langston wrote these programs to measure hydrogen spectra and detect events such as cosmic rays.
The [LightWork memos](https://rail.wvu.edu/lightwork/) and the [observing notes](observing-notes.md) describe how to use them, and the programs keep the names used there.

![NsfIntegrate60 with the hydrogen line of the Milky Way at 1420.5 MHz](images/integrate60-hydrogen-line.png)

*NsfIntegrate60 with an Airspy and a horn. The peak near 1420.5 MHz is hydrogen in the Milky Way.*

## Run a program

[Install DSPIRA software](../../docs/installation.md) first. Then start the program from this folder, so that it finds its settings (`.conf`) and notes (`.not`) files:

```sh
cd applications/nsf
python3 NsfIntegrate24.py
```

To change a program, open its flowgraph from the same folder, for example `gnuradio-companion NsfIntegrate24.grc`.

The supplied settings and calibration files (`Hot.hot`, `Cold.ast`, `Ref.ast`) come from earlier telescopes.
Enter your own settings and make your own calibration before you keep data.
Spectra are saved in `applications/data`, events in `applications/events`, and the event log in `applications/eventlog`.

## Choose a program

The first part of each name says what the program does:

- `NsfIntegrate` averages and records spectra.
- `NsfDetect` detects and records short events.
- `NsfWatch` does both at once.

The number is the bandwidth: 24 means 2.4 MHz, and 100 means 10 MHz.
`NoGui` programs run without a window, and `Web` programs show their plots in a web browser.
`Hist` and `Log` programs are variants of `NsfDetect`.

| Number | Radio | Programs |
| --- | --- | --- |
| 24 | RTL-SDR | `NsfIntegrate24`, `NsfDetect24`, `NsfWatch24` |
| 25 | Airspy | `NsfIntegrate25`, `NsfDetect25`, `NsfWatch25` |
| 30 | Airspy Mini | `NsfIntegrate30`, `NsfDetect30`, `NsfWatch30` |
| 31 | PlutoSDR | `NsfIntegrate31` |
| 45 | PlutoSDR | `NsfIntegrate45`, `NsfDetect45`, `NsfDetectHist45`, `NsfWatch45` |
| 60 | Airspy Mini | `NsfIntegrate60`, `NsfDetect60`, `NsfDetectHist60` (flowgraph only), `NsfDetectLog60`, `NsfWatch60`, `NsfWatchNoGui60` |
| 80 | SDRplay RSP1A | `NsfIntegrate80`, `NsfDetect80`, `NsfWatch80`, `NsfWatchNoGui80`, `NsfIntegrate80Web`, `NsfDetect80Web`, `NsfWatch80Web` |
| 90 | SDRplay RSP1A | `NsfIntegrate90` (program only), `NsfDetect90`, `NsfWatch90`, `NsfWatch90NoGui` |
| 100 | Airspy | `NsfIntegrate100`, `NsfDetect100`, `NsfWatch100`, `NsfWatch100NoGui` |

The PlutoSDR, SDRplay and browser programs need [more software](../../docs/receivers.md).

![NsfDetect60 with a noise source](images/detect60-noise-source.png)

*NsfDetect60 with an Airspy Mini and a noise source. The event is in the middle of the plot.*

## Tests and demonstrations

- `NsfPing` tests the event detector by sending short pulses with a PlutoSDR. It transmits, so connect it with a cable and attenuators, never to an antenna.
- `vectordemo`, `vectordemo_c` and `vectordemo_c2` try the averaging and median blocks on a simulated signal. They need no radio.
- `vectordemoWeb` and `vectordemobokeh` do the same in a web browser.
- `NsfSdrplayTest80` and `demorsp1a` are simple checks of an SDRplay RSP1A.

`vectordemo_c`, `vectordemobokeh` and `demorsp1a` are flowgraphs only.
The [example spectra](example-spectra/) are three hot loads and fourteen sky spectra from May 29, 2020.

## Differences from gr-radio_astro

These are copies of the programs in [gr-radio_astro](https://github.com/WVURAIL/gr-radio_astro), which stays available for existing set-ups.
Here they use the DSPIRA blocks and GNU Radio 3.10, and the older ones are converted to it.
These differences change the recorded data:

- Each event file has the time, peak and noise level of its own event. In versions since 2021 it has those of the event before.
- Saved spectra count each input spectrum once, also when several arrive together.
- `NsfWatch90`, `NsfWatch90NoGui` and `NsfWatch100NoGui` record events of 2048 samples, the most the detector can hold. They asked for 4096, so half of the samples were lost.
- `NsfIntegrate60` and `NsfWatch60` do not turn on automatic IQ balance. With a LimeSDR Mini it nearly removed the I channel within 40 seconds.
