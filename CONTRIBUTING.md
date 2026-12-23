# Contributing

## Where things go

- `programs/`: programs, settings and calibration files. Each program is a flowgraph (`.grc`) and the Python file made from it. Change the flowgraph, then make the Python file again with `grcc NsfIntegrate24.grc` in that folder.
- `lib/`, `include/`, `python/` and `grc/`: the blocks, in GNU Radio's standard layout. The package is `gr-lightwork`, and Python loads it with `from gnuradio import lightwork`.
- New memos belong in [lightwork-memos](https://github.com/WVURAIL/lightwork-memos), lessons in [dspira-site](https://github.com/WVURAIL/dspira-site).

## Add a block

GNU Radio's own tool makes the files, puts them in the right folders and adds them to the build. For example:

```sh
gr_modtool add square_ff
```

Name a block after what it does, in lowercase with underscores, and end with its input and output types: `ff` is float in and out, `cc` is complex in and out, and a `v` means vectors, as in `vff`.
The tool then uses that name everywhere: `lib/square_ff_impl.cc`, `python/lightwork/qa_square_ff.py` for its test, and the ID `lightwork_square_ff` in Companion.

## Keep the existing names

The first eight blocks have IDs that start with `radio_astro_`, because saved flowgraphs look for them.
Memos and lessons depend on the program names, the settings names and the file formats too.

## Check your change

```sh
cmake -S . -B build -DPYTHON_EXECUTABLE=/usr/bin/python3
cmake --build build
ctest --test-dir build --output-on-failure
PYTHONNOUSERSITE=1 /usr/bin/python3 scripts/check_programs.py
```

The last command generates every flowgraph and compares it with the saved program. It skips flowgraphs whose receiver plugin is not installed. None of these checks use a receiver, so say which one you tested with.
