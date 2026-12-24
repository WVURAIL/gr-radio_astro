# Glen Langston's programs

Programs for horn radio telescopes. They measure hydrogen spectra and detect events such as cosmic rays.
[LightWork Memos](https://rail.wvu.edu/lightwork/) 20, 23, 28 and 32 and an [example observation](../../docs/example-observation.md) use them, and the programs keep the names used there.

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
| 60 | Airspy Mini | `NsfIntegrate60`, `NsfDetect60`, `NsfDetectHist60`, `NsfDetectLog60`, `NsfWatch60`, `NsfWatchNoGui60` |
| 80 | SDRplay RSP1A | `NsfIntegrate80`, `NsfDetect80`, `NsfWatch80`, `NsfWatchNoGui80`, `NsfIntegrate80Web`, `NsfDetect80Web`, `NsfWatch80Web` |
| 90 | SDRplay RSP1A | `NsfIntegrate90` (program only), `NsfDetect90`, `NsfWatch90`, `NsfWatch90NoGui` |
| 100 | Airspy | `NsfIntegrate100`, `NsfDetect100`, `NsfWatch100`, `NsfWatch100NoGui` |

The PlutoSDR, SDRplay and browser programs need [more software](../../docs/receivers.md).
The [flowgraph of NsfIntegrate90](https://github.com/WVURAIL/gr-radio_astro/blob/gr37-maint/examples/NsfIntegrate90.grc) is for GNU Radio 3.7.

## Run a program

[Install gr-radio_astro](../../docs/installation.md) first.
The programs save your settings and calibration in their own folder, so make a copy of it once. From the `gr-radio_astro` folder:

```sh
mkdir -p ~/telescope
cp -r examples/nsf ~/telescope/
```

Start a program from your copy, so that it finds its settings (`.conf`) and notes (`.not`) files:

```sh
cd ~/telescope/nsf
python3 NsfIntegrate24.py
```

To change a program, open its flowgraph from the same folder, for example `gnuradio-companion NsfIntegrate24.grc`.

Spectra are saved in `~/telescope/data` and events in `~/telescope/events`. Most programs that detect events also keep a log in `~/telescope/eventlog`.
Receivers deliver samples in blocks, and an event gets its time when its block arrives. It can be late by one block: 11 ms for an Airspy Mini at 6 MHz, 55 ms for an RTL-SDR at 2.4 MHz.
The supplied settings and calibration files (`Hot.hot`, `Cold.ast`, `Ref.ast`) come from earlier telescopes.
Before you keep data, enter your own settings and make your own calibration.
The longitude and latitude have no box in the windows: change the `TELLON` and `TELLAT` lines in the program's `.not` files.
West is negative, and decimal degrees such as `-79.84` also work. Some memos call this file `Watch.not`.

| Program | Notes files |
| --- | --- |
| `NsfIntegrate24` | `Integrate24.not` |
| `NsfWatch24` | `Integrate24.not` and `Integrate24Event.not` |
| `NsfDetect24` | `Detect24.not` |
| `NsfDetect80`, `NsfDetect80Web` | `Integrate80Event.not` |
| `NsfDetect90` | `Integrate90Event.not` |

The other programs follow the first three rows, with their own number.

## Use the window

- Press Enter after you type a value. Until then the program uses the old one.
- Set the elevation before you record. Above 0 means the sky, saved as `.ast` files; 0 or below means the ground, saved as `.hot` files.
- Choose **AVERAGE** to record spectra and **Write** to record events. Some programs have boxes to tick instead: **Write Spectra**, **Write Events** or **Event Write**.
- Programs with a window wait until you start the recording. The `NoGui` programs and `NsfWatch80Web` record at once, so check their settings files first. Press Ctrl+C to stop a `NoGui` program.
- Restart the program after you change the FFT size, the sample size or the device.
- An FFT size can be 32 to 16,384. If a program does not start after you typed a wrong value, correct the value in its settings file, for example `Integrate24.conf`.
- `bias=1` in the **Dev** box sends power for an amplifier up the antenna cable. Change it to `bias=0` if yours has its own power.
- For a PlutoSDR, the **Dev** box has its address, such as `uri=ip:pluto.local`. `NsfIntegrate31` and `NsfIntegrate45` do not have this box: change the `device` line in `Integrate31.conf` or `Integrate45.conf`.

![NsfDetect60 with a noise source](../../docs/images/detect60-noise-source.png)

*NsfDetect60 with an Airspy Mini and a noise source. The event is in the middle of the plot.*

To calibrate, follow the steps on pages 7 and 8 of [LightWork Memo 28](https://rail.wvu.edu/lightwork/memos/memo-028-r7.pdf).

To look at saved spectra and events, use Glen Langston's [analysis programs](https://github.com/glangsto/analyze).

## Update your copy

After you [update gr-radio_astro](../../docs/installation.md#update), copy the new programs too.
This replaces flowgraphs you changed, so save those under another name first. From the `gr-radio_astro` folder:

```sh
cp examples/nsf/*.py examples/nsf/*.grc ~/telescope/nsf/
```

Do not repeat the first copy. It would replace your settings and calibration.

If you already have a folder from the [original version](https://github.com/WVURAIL/gr-radio_astro/tree/main), copy the new `.py` and `.grc` files into it in the same way. Your settings and notes still work, but check three things:

- `TELLON` and `TELLAT` are 0 in the old `Integrate31.not` and `Integrate80.not`. Enter your position.
- `nsimga` is 0.5 in the old `Detect30.conf`, so it records noise. Use 5.5.
- Make your calibration files again.

## Tests and demonstrations

- `NsfPing` tests the event detector by sending short pulses with a PlutoSDR. It transmits, so connect it with a cable and attenuators, never to an antenna.
- `vectordemo` tries the averaging and median blocks on a simulated signal. It needs no radio. `vectordemoWeb` does the same in a web browser.
- `NsfSdrplayTest80` is a simple check of an SDRplay RSP1A.

## Files

| Files | What they hold |
| --- | --- |
| `.grc`, `.py` | A flowgraph, and the program made from it |
| `.conf` | Settings. The program saves them when you change a value in its window |
| `.not` | Notes for the saved data, such as the observer and the telescope's position |
| `Hot.hot`, `Cold.ast`, `Ref.ast` | Calibration from earlier telescopes. Replace it with your own |
| [example-spectra](example-spectra/) | Three hot loads and fourteen sky spectra from May 29, 2020 |

## Differences from the original version

The [original programs](https://github.com/WVURAIL/gr-radio_astro/tree/main/examples/nsf) stay available for existing set-ups. Here all programs use GNU Radio 3.10.

### Check your earlier recordings

These corrections change the recorded data. If you recorded with the original version, check your files for them:

- Each event file has the time, peak and noise level of its own event. In the original version since 2021 it has those of the event before, and about 1 event in 400 gets a time one second early.
- Saved sky positions are right. In the original version they are up to 0.4 degrees off, and a declination or Galactic latitude between 0 and -1 degree is saved without its minus sign.
- Averages count each spectrum once. In the original version the `NsfIntegrate` programs also count spectra that never arrived, so calibration files made there, and the temperatures calculated from them, can be wrong. This includes the supplied `Hot.hot`, `Cold.ast` and `Ref.ast`. Make them again.
- `Count` in a spectrum file is the number of spectra in the average. In the original version it is the square of `NAVE`. For those files, use `NAVE` times `NMEDIAN`.
- A frequency, bandwidth, observer or telescope name typed in the window reaches the saved files at once. In the original version several programs go on writing the values they started with.
- A new averaging time, frequency, bandwidth, gain or pointing starts a new average. In the original version the first spectrum after a change can mix both, and so can a calibration file if you change the gain while you save it.
- All three gains are saved with events, each under its own number. The third gain of `NsfIntegrate24`, `NsfWatch25`, `NsfWatch100` and `NsfWatch100NoGui` reaches the receiver. In the original version they use the second gain for it, so check `gain3` in your settings.
- `NsfIntegrate60` uses the azimuth and elevation that you type. In the original version it has lists, and changes an elevation of 45 to 40.
- Events can have up to 16,384 samples. In the original version only 2048 are kept. Longer events lose the rest and their noise level is too low, so `NsfWatch90`, `NsfWatch90NoGui` and `NsfWatch100NoGui` react to weaker signals there.
- `NsfIntegrate60` and `NsfWatch60` do not turn on automatic IQ balance. It nearly removes the I channel within seconds. A spectral line then looks too weak, with a false copy on the other side of the center.

### What works differently

- Programs wait until you start the recording, except the `NoGui` programs and `NsfWatch80Web`. In the original version many of them record at once.
- Events that arrive together are saved, if they are at least one sample window apart. Weak signals are searched from the start.
- `NsfIntegrate60` and `NsfWatch60` keep the averaging time when you change the bandwidth or the FFT size. In the original version they go back to the one they started with.
- `NsfDetect25` uses the gains that you type. In the original version it turns on automatic gain.
- The trigger level is kept when a program restarts. In the original version six programs forget it.
- The PlutoSDR programs open the address in their settings. It needs `uri=` in front: if you bring a `.conf` file with `ip:pluto.local`, change it to `uri=ip:pluto.local`. The driver ignores the old form.
- An FFT size of 4096 works. In the original version the `NsfIntegrate` and `NsfWatch` programs, except those for the PlutoSDR, then save nothing.
- `NsfDetect30` no longer records plain noise as events.

The programs also open on computers with fewer than four processor cores.
