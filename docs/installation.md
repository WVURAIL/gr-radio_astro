# Install LightWork software

These steps are for GNU Radio 3.10 on Ubuntu 22.04, 24.04 or 26.04. Install the packages it needs:

```sh
sudo apt-get update
sudo apt-get install gnuradio-dev gr-osmosdr airspy cmake build-essential git python3-ephem
```

LimeSDR, PlutoSDR and SDRplay receivers need [their own drivers](receivers.md) as well.
Then download, build, test and install:

```sh
git clone https://github.com/WVURAIL/lightwork-software.git
cd lightwork-software
cmake -S . -B build -DPYTHON_EXECUTABLE=/usr/bin/python3
cmake --build build
ctest --test-dir build --output-on-failure
sudo cmake --install build
sudo ldconfig
python3 -c "from gnuradio import lightwork; print(lightwork.__file__)"
```

Next, [run a program](../README.md#run-a-program).

For GNU Radio 3.8 or 3.7, use the `gr38` or `gr37-maint` branch of [gr-radio_astro](https://github.com/WVURAIL/gr-radio_astro) instead.

## Update

In the `lightwork-software` folder, run `git pull --ff-only`. Then repeat the `apt-get install`, build, test and install commands above; a new version can need more packages.
[Update your copy of the programs](../README.md#update-your-copy) as well.
