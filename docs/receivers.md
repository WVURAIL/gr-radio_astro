# Drivers for other receivers

The [installation steps](installation.md) cover Airspy and RTL-SDR receivers. Some programs need more software.
An RTL-SDR Blog V4 needs Ubuntu 24.04 or 26.04, because the driver in 22.04 is too old for it.

## LimeSDR

```sh
sudo apt-get install gr-limesdr
```

## PlutoSDR

Glen Langston's programs in [examples/nsf](../examples/nsf/) need this driver. The classroom flowgraph for the PlutoSDR does not.

On Ubuntu 26.04:

```sh
sudo apt-get install soapysdr-module-plutosdr
```

On Ubuntu 22.04 or 24.04, build the driver:

```sh
sudo apt-get install libiio-dev libad9361-dev libsoapysdr-dev
git clone https://github.com/pothosware/SoapyPlutoSDR.git
cd SoapyPlutoSDR
cmake -S . -B build
cmake --build build
sudo cmake --install build
sudo ldconfig
```

## SDRplay

Install the [SDRplay API](https://www.sdrplay.com/api/) first, then build [gr-sdrplay3](https://github.com/fventuri/gr-sdrplay3):

```sh
git clone https://github.com/fventuri/gr-sdrplay3.git
cd gr-sdrplay3
cmake -S . -B build
cmake --build build
sudo cmake --install build
sudo ldconfig
```

## Plots in a web browser

The `Web` programs and `vectordemobokeh` need [gr-bokehgui](https://github.com/gnuradio/gr-bokehgui) and Ubuntu 24.04 or 26.04.

1. Install pip and Node.js:

   ```sh
   sudo apt-get install python3-pip nodejs
   ```

2. Install Bokeh 3.5 to 3.9; gr-bokehgui does not work with Bokeh 3.10 yet. On Ubuntu 26.04:

   ```sh
   pip install --user --break-system-packages "bokeh>=3.5,<3.10"
   ```

   On Ubuntu 24.04, keep NumPy below version 2 as well, because GNU Radio there does not start with NumPy 2:

   ```sh
   pip install --user --break-system-packages "bokeh>=3.5,<3.10" "numpy<2"
   ```

3. Build and install gr-bokehgui:

   ```sh
   git clone https://github.com/gnuradio/gr-bokehgui.git
   cd gr-bokehgui
   cmake -S . -B build
   cmake --build build
   sudo cmake --install build
   sudo ldconfig
   ```
