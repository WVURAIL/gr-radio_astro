# Contributing

Send telescope application, DSPIRA block, and observation-processing changes here.
Send lessons and worksheets to [dspira-site](https://github.com/WVURAIL/dspira-site).
Send physical designs to [dspira-hardware](https://github.com/WVURAIL/dspira-hardware).

## Add or edit files

- Place telescope flowgraphs in the appropriate `applications/` topic folder.
- Place teaching flowgraphs in the appropriate `examples/` topic folder.
- Update the matching `catalog.json` when adding or moving a flowgraph.
- Keep author and license notices with imported material.
- Use lowercase, descriptive names: hyphens for flowgraphs and folders, underscores for Python files.
- Keep the IDs of the existing blocks, which start with `radio_astro_`. Saved flowgraphs look for them.
- Add old-to-new entries in `docs/file-map.json` when moving existing files.
- Update affected lesson links in `dspira-site` before publishing a move.

Generate folder indexes after changing a catalog:

```sh
python3 scripts/render_catalogs.py
```

## Add a block

The blocks have GNU Radio's standard package layout. The package is `gr-dspira`, and Python loads it with `from gnuradio import dspira`.
GNU Radio's own tool makes the files, puts them in the right folders and adds them to the build. For example:

```sh
gr_modtool add square_ff
```

Name a block after what it does, in lowercase with underscores, and end with its input and output types: `ff` is float in and out, `cc` is complex in and out, and a `v` means vectors, as in `vff`.
The tool then uses that name for the code, its test `qa_square_ff.py`, and the ID `dspira_square_ff` in Companion.

## Validate

Follow the [installation guide](docs/installation.md) for GNU Radio dependencies.
Then run:

```sh
python3 scripts/check_flowgraphs.py
python3 scripts/render_catalogs.py --check
cmake -S . -B build -DPYTHON_EXECUTABLE=/usr/bin/python3
cmake --build build
ctest --test-dir build --output-on-failure
python3 tests/data-processing/test_parse_pointing.py
MPLBACKEND=Agg python3 tests/data-processing/test_pipeline.py
python3 -m unittest discover -s reference/signal-sources -p 'qa_*.py'
PYTHONNOUSERSITE=1 GRC_BLOCKS_PATH="$PWD/grc" /usr/bin/python3 scripts/check_generation.py --examples
```

Generation checks do not operate receiver hardware.
Include the GNU Radio version, receiver model, and tests performed in a pull request.
Record hardware results separately from generation checks.
