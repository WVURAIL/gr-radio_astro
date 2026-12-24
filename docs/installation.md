# Install gr-rail

These steps are for GNU Radio 3.10 on Ubuntu 22.04, 24.04 or 26.04. Install the packages it needs:

```sh
sudo apt-get update
sudo apt-get install gnuradio-dev gr-osmosdr airspy cmake build-essential git python3-ephem python3-h5py python3-matplotlib python3-yaml
```

LimeSDR and SDRplay receivers need [their own drivers](receivers.md) as well, and so do Glen Langston's programs for the PlutoSDR.
Then download, build, test and install:

```sh
git clone --branch new-site --single-branch https://github.com/WVURAIL/gr-radio_astro.git gr-rail
cd gr-rail
cmake -S . -B build -DPYTHON_EXECUTABLE=/usr/bin/python3
cmake --build build
ctest --test-dir build --output-on-failure
sudo cmake --install build
sudo ldconfig
python3 -c "from gnuradio import rail; print(rail.__file__)"
```

The first `cmake` command may print deprecation warnings and a line that starts with `fatal: No annotated tags can describe`. Both are harmless.

If GNU Radio Companion is open, restart it. The blocks are under **RAIL**.

Next, run [one of Glen Langston's programs](../examples/nsf/README.md#run-a-program) or open a [classroom flowgraph](../examples/dspira/README.md).

For GNU Radio 3.8 or 3.7, use the `gr38` or `gr37-maint` branch of [gr-radio_astro](https://github.com/WVURAIL/gr-radio_astro) instead.

## Update

If you changed files in the `gr-rail` folder or ran Glen Langston's programs there, save copies of your files. The first command undoes all changes:

```sh
git restore .
git pull --ff-only
```

If Git asks for a username or says that it `couldn't find remote ref`, your copy came from an address that no longer exists. Move it to the new one:

```sh
git remote set-url origin https://github.com/WVURAIL/gr-radio_astro.git
git remote set-branches origin new-site
git fetch origin
git switch -c new-site --track origin/new-site
```

Then repeat the `apt-get install`, build, test and install commands above; a new version can need more packages.
If you run Glen Langston's programs, [update your copy of them](../examples/nsf/README.md#update-your-copy) as well.

## Older packages

- **gr-radio_astro** can stay installed. Its programs keep using its own blocks, and so do its flowgraphs if both packages are in `/usr/local`, the usual place.
- **dspira-software** and **lightwork-software** are now part of gr-rail. Uninstall them first: in the folder of each, run `sudo xargs rm -f < build/install_manifest.txt`. The same command in the `gr-rail` folder removes gr-rail.

If Companion is open, restart it.
