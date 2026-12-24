# Install gr-radio_astro

These steps are for GNU Radio 3.10 on Ubuntu 22.04, 24.04 or 26.04. If you have used gr-radio_astro before, [read this first](#if-you-have-the-original-version).

Install the packages it needs:

```sh
sudo apt-get update
sudo apt-get install gnuradio-dev gr-osmosdr airspy cmake build-essential git python3-ephem python3-h5py python3-matplotlib python3-yaml
```

LimeSDR and SDRplay receivers need [their own drivers](receivers.md) as well, and so do Glen Langston's programs for the PlutoSDR.
Then download, build, test and install:

```sh
git clone --branch new-site --single-branch https://github.com/WVURAIL/gr-radio_astro.git
cd gr-radio_astro
cmake -S . -B build -DPYTHON_EXECUTABLE=/usr/bin/python3
cmake --build build
ctest --test-dir build --output-on-failure
sudo cmake --install build
sudo ldconfig
python3 -c "from gnuradio import radio_astro; print(radio_astro.__file__)"
```

The first `cmake` command may print deprecation warnings and a line that starts with `fatal: No annotated tags can describe`. Both are harmless.

If GNU Radio Companion is open, restart it. The blocks are under **radio_astro**.

Next, run [one of Glen Langston's programs](../examples/nsf/README.md#run-a-program) or open a [classroom flowgraph](../examples/dspira/README.md).

For GNU Radio 3.8 or 3.7, use the `gr38` or `gr37-maint` branch instead.

## Update

If you changed files in the `gr-radio_astro` folder or ran Glen Langston's programs there, save copies of your files. The first command undoes all changes:

```sh
git restore .
git pull --ff-only
```

If Git answers `Not possible to fast-forward`, download the package again into a new folder, with the commands at the top of this page.

Then repeat the `apt-get install`, build, test and install commands above; a new version can need more packages.
If you run Glen Langston's programs, [update your copy of them](../examples/nsf/README.md#update-your-copy) as well.

## If you have the original version

The new version has the same name as the original and replaces it. Your flowgraphs and programs keep working.

1. Remove the original. In its folder, run:

   ```sh
   sudo xargs rm -f < build/install_manifest.txt
   ```

   The folder itself stays, with your settings and recordings.

2. Download the new version into a folder with another name:

   ```sh
   git clone --branch new-site --single-branch https://github.com/WVURAIL/gr-radio_astro.git gr-radio_astro-new
   cd gr-radio_astro-new
   ```

3. Continue with the `cmake` commands at the top of this page.

The last command there prints where the package is. The line must start with `/usr/local`. If it doesn't, another copy of the original is in the folder that it names, and hides the new version. Delete that folder.

To go back, run the command of step 1 in `gr-radio_astro-new`. Then run `sudo make install && sudo ldconfig` in the `build` folder of the original.
