# Contributing

- Programs, settings and calibration files belong in `programs/`. Each program is a flowgraph (`.grc`) and the Python file made from it. Change the flowgraph, then make the Python file again with `grcc NsfIntegrate24.grc` in that folder.
- Blocks are in `lib/` (C++) and `python/gnuradio/lightwork/`, with their Companion definitions in `grc/`.
- New memos belong in [lightwork-memos](https://github.com/WVURAIL/lightwork-memos), lessons in [dspira-site](https://github.com/WVURAIL/dspira-site).

Keep the program names, block IDs, settings names and file formats. Memos, lessons and saved flowgraphs depend on them.

Before you open a pull request, run:

```sh
cmake -S . -B build -DPYTHON_EXECUTABLE=/usr/bin/python3
cmake --build build
ctest --test-dir build --output-on-failure
PYTHONNOUSERSITE=1 /usr/bin/python3 scripts/check_programs.py
```

The last command generates every flowgraph and compares it with the saved program. It skips flowgraphs whose receiver plugin is not installed. None of these checks use a receiver, so say which one you tested with.
