# gr-radio_astro

GNU Radio blocks and programs for radio astronomy, from the [WVU Radio Astronomy Instrumentation Laboratory](https://rail.wvu.edu/).
This is the new version of the package, on the branch `new-site`. The original version is on [`main`](https://github.com/WVURAIL/gr-radio_astro/tree/main). Flowgraphs and programs made with the original also run with the new one.

**Who it is for:** people who observe with a software-defined radio, and programmers who want these blocks in their own flowgraphs.

**New to this?** The [installation lesson](https://rail.wvu.edu/dspira/install-software/) goes step by step, and the [telescope lessons](https://rail.wvu.edu/dspira/start/#observe) show how to observe.

**Related:** [dspira-lessons](https://github.com/WVURAIL/dspira-lessons/tree/new-site) shows how to use the classroom programs. Some memos in [lightwork](https://github.com/WVURAIL/lightwork/tree/new-site) use Glen Langston's programs.

![NsfIntegrate60 with the hydrogen line of the Milky Way at 1420.5 MHz](docs/images/integrate60-hydrogen-line.png)

*An earlier version of NsfIntegrate60 with an Airspy and a horn. The peak near 1420.5 MHz is hydrogen in the Milky Way.*

## Programs

| Folder | What it holds |
| --- | --- |
| [examples/nsf](examples/nsf/) | Glen Langston's programs for horn telescopes. They measure hydrogen spectra and detect events such as cosmic rays. |
| [examples/dspira](examples/dspira/) | Flowgraphs for the classroom: a calibrated hydrogen spectrometer and an introduction to signal processing. They belong to the [DSPIRA lessons](https://rail.wvu.edu/dspira/), which teachers wrote in an NSF-funded summer course at WVU. |
| [examples/lightning](examples/lightning/) | Kevin Bandura's experimental lightning detectors |
| [examples/transient](examples/transient/) | Andrew Dyck's search for pulsars and fast radio bursts, with simulated data. It needs no receiver. |

All of them use the same blocks, so you install one package.

The [GNU Radio 3.7 archive](archive/gnu-radio-3.7/) has two earlier spectrometer designs for reference.

## Install

Follow the [installation guide](docs/installation.md). Its `git clone` command names the branch; without the name, Git gives you the original version.
The steps are tested on Ubuntu 22.04, 24.04 and 26.04 with GNU Radio 3.10.

## Blocks

The package has [24 blocks](docs/blocks.md) that average, calibrate, record and search radio signals.
GNU Radio Companion lists them under **radio_astro**. In Python:

```python
from gnuradio import radio_astro
```

## If you have the original version

You can keep it. It stays on `main` and gets fixes only, and `git pull` in your folder does not change its version.
The new version has the same name, so it replaces the original on your computer:

- The [installation guide](docs/installation.md#if-you-have-the-original-version) says how to change over, and how to go back.
- Your flowgraphs and Python programs keep working. Seven blocks have a new name, and [the old names](docs/blocks.md#old-names) work as well.
- Did you record data with Glen Langston's programs? [Read what to check](examples/nsf/README.md#check-your-earlier-recordings) in those files.

## Which repository do you need?

Each part of the lab's telescope projects has a page on the website and a repository:

| You want to | On the website | Repository |
| --- | --- | --- |
| Teach a class with ready activities and worksheets | [For teachers](https://rail.wvu.edu/dspira/teach/) | [cra](https://github.com/WVURAIL/cra/tree/new-site) |
| Learn the subject, from signals to observations | [Course](https://rail.wvu.edu/dspira/course/) | [dspira](https://github.com/WVURAIL/dspira/tree/new-site) |
| Build a horn telescope and observe with it | [Build a telescope](https://rail.wvu.edu/dspira/start/) | [dspira-lessons](https://github.com/WVURAIL/dspira-lessons/tree/new-site) |
| Run the telescope software, or use its GNU Radio blocks | [Telescope software](https://rail.wvu.edu/dspira/software/) | **This one** |
| Make the telescope's amplifier | [Amplifier](https://rail.wvu.edu/dspira/hardware/) | [os_radio_astro_hw](https://github.com/WVURAIL/os_radio_astro_hw/tree/new-site) |
| Read what other telescope builders made and measured | [LightWork memos](https://rail.wvu.edu/lightwork/) | [lightwork](https://github.com/WVURAIL/lightwork/tree/new-site) |
| See how a search for pulsars works | [Pulsar search](https://rail.wvu.edu/dspira/research-examples/) | [transient-search](https://github.com/WVURAIL/transient-search) |
| Change the website itself | [rail.wvu.edu](https://rail.wvu.edu/) | [rail.wvu.github.io](https://github.com/WVURAIL/rail.wvu.github.io) |

[This picture](https://github.com/WVURAIL/rail.wvu.github.io/blob/main/.github/REPOSITORIES.md) shows how they fit together.

## More

- [Drivers for LimeSDR, PlutoSDR and SDRplay](docs/receivers.md)
- [How to contribute](CONTRIBUTING.md), and [who wrote what](NOTICE)
- Questions: [rail@wvu.edu](mailto:rail@wvu.edu) or an [issue](https://github.com/WVURAIL/gr-radio_astro/issues)
