# Examples

The `nsf` and `DSPIRA` folders hold GNU Radio Companion flowgraphs (`.grc`). Most of the NSF programs also have a generated `.py` file. Some radios need extra drivers; see [Drivers for other radios](../docs/README.md#drivers-for-other-radios).

## NSF programs

Glen Langston developed these programs to measure hydrogen spectra and detect events such as cosmic rays. The [LightWork memos](https://rail.wvu.edu/lightwork/) and the [wiki](https://github.com/WVURAIL/gr-radio_astro/wiki/Nsf-gr-radio_astro) describe how to use them.

Start them from the `examples/nsf` folder, so that they find their settings (`.conf`) and notes (`.not`) files.

The first part of each name says what the program does:

* `NsfIntegrate`: averages and records spectra
* `NsfDetect`: detects and records short events
* `NsfWatch`: does both at once

The number is the bandwidth: 24 means 2.4 MHz, and 100 means 10 MHz. `NoGui` programs run without a window, and `Web` programs show their plots in a web browser. `Hist` and `Log` programs are variants of `NsfDetect`.

| Number | Radio | Programs |
| --- | --- | --- |
| 24 | RTL-SDR | `NsfIntegrate24`, `NsfDetect24`, `NsfWatch24` |
| 25 | Airspy | `NsfIntegrate25`, `NsfDetect25`, `NsfWatch25` |
| 30 | Airspy Mini | `NsfIntegrate30`, `NsfDetect30`, `NsfWatch30` |
| 31 | PlutoSDR | `NsfIntegrate31` |
| 45 | PlutoSDR | `NsfIntegrate45`, `NsfDetect45`, `NsfDetectHist45`, `NsfWatch45` |
| 60 | Airspy Mini | `NsfIntegrate60`, `NsfDetect60`, `NsfDetectHist60`, `NsfDetectLog60`, `NsfWatch60`, `NsfWatchNoGui60` |
| 80 | SDRplay RSP1A | `NsfIntegrate80`, `NsfDetect80`, `NsfWatch80`, `NsfWatchNoGui80`, `NsfIntegrate80Web`, `NsfDetect80Web`, `NsfWatch80Web` |
| 90 | SDRplay RSP1A | `NsfIntegrate90` (`.py` only), `NsfDetect90`, `NsfWatch90`, `NsfWatch90NoGui` |
| 100 | Airspy | `NsfIntegrate100`, `NsfDetect100`, `NsfWatch100`, `NsfWatch100NoGui` |

Tests and demonstrations:

* `NsfPing`: tests the event detector by sending short pulses with a PlutoSDR. It transmits, so connect it with a cable and attenuators, never to an antenna.
* `vectordemo`, `vectordemo_c`, `vectordemo_c2`: try the averaging and median blocks on a simulated signal; need no radio
* `vectordemoWeb`, `vectordemobokeh`: the same demonstration in a web browser
* `NsfSdrplayTest80`, `demorsp1a`: simple checks of an SDRplay RSP1A

## DSPIRA programs

High school teachers developed these programs in the [Digital Signal Processing in Radio Astronomy (DSPIRA)](https://rail.wvu.edu/dspira/about/) program at West Virginia University from 2017 to 2021. The [DSPIRA lessons](https://rail.wvu.edu/dspira/) explain the ideas behind them.

* `spectrometer_w_cal`: a spectrometer with hot and cold calibration, for an Airspy
* `interferometer_simpleSpectrometer_Lime_adding`: records the spectra of two horns and of their sum, for a LimeSDR with two receive channels
* `interferometer_simpleSpectrometer_Lime_multiplying`: records the spectra of two horns and the magnitude and phase of their product, for the same radio

They save files in the folder they run from. To save somewhere else, change the `prefix` variables.
