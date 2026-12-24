# gr-rail

GNU Radio blocks and programs for radio astronomy, from the [WVU Radio Astronomy Instrumentation Laboratory](https://rail.wvu.edu/).
gr-rail is the current version of gr-radio_astro. It is on this branch, `new-site`, and opens the flowgraphs made with the original package on `main`.

**Who it is for:** people who observe with a software-defined radio, and programmers who want these blocks in their own flowgraphs.

**New to this?** The [installation lesson](https://rail.wvu.edu/dspira/install-software/) goes step by step, and the [telescope lessons](https://rail.wvu.edu/dspira/start/#observe) show how to observe.

![NsfIntegrate60 with the hydrogen line of the Milky Way at 1420.5 MHz](docs/images/integrate60-hydrogen-line.png)

*An earlier version of NsfIntegrate60 with an Airspy and a horn. The peak near 1420.5 MHz is hydrogen in the Milky Way.*

## Programs

| Folder | What it holds |
| --- | --- |
| [examples/nsf](examples/nsf/) | Glen Langston's programs for horn telescopes. They measure hydrogen spectra and detect events such as cosmic rays. The [LightWork memos](https://rail.wvu.edu/lightwork/) describe them. |
| [examples/dspira](examples/dspira/) | Flowgraphs for the classroom: a calibrated hydrogen spectrometer and an introduction to signal processing. They belong to the [DSPIRA lessons](https://rail.wvu.edu/dspira/), which teachers wrote in an NSF-funded summer course at WVU. |
| [examples/lightning](examples/lightning/) | Kevin Bandura's experimental lightning detectors |
| [examples/transient](examples/transient/) | Andrew Dyck's search for pulsars and fast radio bursts, with simulated data. It needs no receiver. |

All of them use the same blocks, so you install one package.

## Install

Follow the [installation guide](docs/installation.md). Its `git clone` command names the branch; without the name, Git gives you the older package.
The steps are tested on Ubuntu 22.04, 24.04 and 26.04 with GNU Radio 3.10.

## Blocks

The package has [24 blocks](docs/blocks.md) that average, calibrate, record and search radio signals.
GNU Radio Companion lists them under **RAIL**. In Python:

```python
from gnuradio import rail
```

## If you use gr-radio_astro

You can keep it. Both packages can be on one computer. The original stays on the [`main` branch](https://github.com/WVURAIL/gr-radio_astro) for existing set-ups, and gets fixes only.

- `git pull` in your old folder does not bring this version. The [installation guide](docs/installation.md) makes a new folder, `gr-rail`.
- Flowgraphs saved with gr-radio_astro open here. Companion marks their blocks as old names, and they work like the new ones.
- In your own Python programs, change `radio_astro` to `rail` and check the [list of new names](docs/blocks.md#names-in-gr-radio_astro).
- Did you record data with Glen Langston's programs? [Read what to check](examples/nsf/README.md#check-your-earlier-recordings) in those files.

## Which repository do you need?

The lab's telescope projects are in eight repositories, one for each purpose:

| You want to | Repository |
| --- | --- |
| Teach a class with ready activities and worksheets | [cra](https://github.com/WVURAIL/cra/tree/new-site) |
| Take the whole course, from signals to observations | [dspira](https://github.com/WVURAIL/dspira/tree/new-site) |
| Build a horn telescope and observe with it | [dspira-lessons](https://github.com/WVURAIL/dspira-lessons/tree/new-site) |
| Run the telescope software, or use its GNU Radio blocks | **This one** |
| Make the telescope's amplifier | [os_radio_astro_hw](https://github.com/WVURAIL/os_radio_astro_hw/tree/new-site) |
| Read what other telescope builders made and measured | [lightwork](https://github.com/WVURAIL/lightwork/tree/new-site) |
| See how a search for pulsars works | [gr-transient](https://github.com/WVURAIL/gr-transient/tree/new-site) |
| Change the website itself | [rail.wvu.github.io](https://github.com/WVURAIL/rail.wvu.github.io) |

[This chart](https://github.com/WVURAIL/rail.wvu.github.io/blob/main/.github/REPOSITORIES.md) shows how they are related.

## More

- [Drivers for LimeSDR, PlutoSDR and SDRplay](docs/receivers.md)
- [How to contribute](CONTRIBUTING.md), and [who wrote what](NOTICE)
- Questions: [rail@wvu.edu](mailto:rail@wvu.edu) or an [issue](https://github.com/WVURAIL/gr-radio_astro/issues)
