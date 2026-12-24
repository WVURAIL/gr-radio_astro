# Contributing

Open an [issue](https://github.com/WVURAIL/gr-radio_astro/issues) or a pull request, or write to [rail@wvu.edu](mailto:rail@wvu.edu).
Choose `new-site` as the base branch of a pull request; GitHub suggests `main`, which is the older package.

## What belongs here

Everything here is GNU Radio: blocks, flowgraphs, and programs made from flowgraphs. Other work has its own place:

| Work | Where |
| --- | --- |
| Lessons, worksheets, and scripts for lessons | The [DSPIRA website](https://rail.wvu.edu/dspira/). Its [guide](https://github.com/WVURAIL/rail.wvu.github.io/blob/main/dspira/CONTRIBUTING.md) says which branch |
| Telescope and amplifier designs | [os_radio_astro_hw](https://github.com/WVURAIL/os_radio_astro_hw/tree/new-site) |
| Notebooks and notes for finding pulsars and FRBs | [gr-transient](https://github.com/WVURAIL/gr-transient/tree/new-site) |
| LightWork memos | [lightwork](https://github.com/WVURAIL/lightwork/tree/new-site) |

## Layout

The package has GNU Radio's [standard layout](https://wiki.gnuradio.org/index.php/OutOfTreeModules):

| Folder | What it holds |
| --- | --- |
| `python/rail` | Blocks in Python, and a test `qa_<block>.py` for every block |
| `lib`, `include` | Blocks in C++ |
| `grc` | Definitions for GNU Radio Companion. `grc/deprecated` has the old names from gr-radio_astro |
| `examples` | Flowgraphs and programs |
| `docs` | Guides |
| `apps`, `cmake` | Files that GNU Radio's build needs |

## Add a block

GNU Radio's own tool makes the files, puts them in the right folders and adds them to the build:

```sh
gr_modtool add moving_sum_vff
```

Name a block after what it does, in lowercase with underscores.
If it has versions for several data types, end the name with the input and output type: `ff` is float in and out, `cc` is complex in and out, and a `v` means vectors, as in `vff`.
The tool uses that name everywhere, and the block's ID in Companion becomes `rail_moving_sum_vff`.

In the new `grc/rail_moving_sum_vff.block.yml`, set the category to one of the groups under RAIL, for example `'[RAIL]/Averaging'`.
Give every setting a default and a readable label without underscores, and write the documentation.

GNU Radio passes any number of items to a block at a time. Test that the result does not depend on it.

## Change a flowgraph or program

The Python files in `examples/nsf` are made from the flowgraphs beside them.
Change the flowgraph, then make the program again, for example with `grcc NsfIntegrate24.grc` in that folder.
GNU Radio 3.10.1 makes files that every later 3.10 version can run.

## Add a program

1. In `examples/nsf`, open the flowgraph of the closest program and save it under a new name, for example `NsfIntegrate50.grc`. The [first part says what it does and the number is the bandwidth](examples/nsf/README.md#choose-a-program).
2. In the **Options** block, change the ID to the same name.
3. In the variable `ObsName`, put a name for the settings. `NsfIntegrate50` and `NsfWatch50` both use `Integrate50`, and `NsfDetect50` uses `Detect50`.
   The program reads its settings from `Integrate50.conf` and its notes from `Integrate50.not`. The `NsfWatch` programs, and a few of the `NsfDetect` programs, read the notes for events from `Integrate50Event.not`.
   Copy the files of the closest program. The [table of notes files](examples/nsf/README.md#run-a-program) shows which ones it has.
4. Set the receiver, frequency and bandwidth, and try the program.
5. Make the Python file with `grcc NsfIntegrate50.grc`.
6. Add the program to the table in [examples/nsf/README.md](examples/nsf/README.md).

A program for the classroom goes in `examples/dspira`.

## Keep the existing names

Saved flowgraphs, lessons and memos depend on the block IDs and their settings, on the program names, and on the file formats.
If a block needs a new name, move its old definition to `grc/deprecated`.

## Check your change

Install the packages in the [installation guide](docs/installation.md), then run:

```sh
cmake -S . -B build -DPYTHON_EXECUTABLE=/usr/bin/python3
cmake --build build
ctest --test-dir build --output-on-failure
/usr/bin/python3 .github/check_flowgraphs.py
```

The last command generates every flowgraph and compares the saved programs with them. It skips flowgraphs whose receiver driver is not installed.
None of these checks use a receiver, so say which one you tested with.

If you changed a block or a telescope program, also [run the programs with a simulated receiver](.github/radio-check/README.md).

## Fix an old version

Only this branch, `new-site`, gets improvements. The older branches get fixes, because lessons and papers link to them. Keep their file names, block names and settings as they are.
Test a fix with the GNU Radio version of its branch:

| Branch | GNU Radio | Ubuntu that has it |
| --- | --- | --- |
| `main`, `gr310`, `lightning_dev` | 3.10 | 22.04 and later |
| `gr38`, `gr38-maint`, `gr38_dev` | 3.8 | 20.04 |
| `gr37-maint`, `master` | 3.7 | 18.04 |

Don't delete these branches. Lessons, the wiki and other websites send people to several of them.
Keep `dedisperse`, `gr310-old`, `new_examples` and `systemp_calibration` too. They are old experiments whose work is not on `main`.

With Docker you don't have to install an old Ubuntu: `docker run -it --rm ubuntu:20.04` opens one. For 18.04, add `--ulimit nofile=1024:1024`, which GNU Radio 3.7 needs in a container.
Then install that Ubuntu's GNU Radio:

```bash
apt-get update && apt-get install -y gnuradio gr-osmosdr xvfb xauth
```

The container has no screen, so start a program with `xvfb-run -a python3 program.py` (`python2` on 18.04).
