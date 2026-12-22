# gr-radio_astro

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.14583456.svg)](https://doi.org/10.5281/zenodo.14583456)


This package provides GNU Radio blocks and `grc` flowgraphs for radio astronomy observations with software-defined radios.

It holds two sets of programs:

1. The NSF Integrate and Detect programs, developed by Dr. Glen Langston, measure the hydrogen line and detect events such as cosmic rays. For more details, see the [wiki](https://github.com/WVURAIL/gr-radio_astro/wiki/Nsf-gr-radio_astro) and the [LightWork memos](https://rail.wvu.edu/lightwork/).
2. The DSPIRA programs were developed by and for high school teachers in the [Digital Signal Processing in Radio Astronomy (DSPIRA)](https://www.nsf.gov/awardsearch/show-award/?AWD_ID=1611114) program, funded by the NSF at West Virginia University from 2017 to 2021. The [DSPIRA website](https://rail.wvu.edu/dspira/) has [more about the program](https://rail.wvu.edu/dspira/about/), with lessons and guides for using radio astronomy in a high school classroom.

The [examples page](../examples/README.md) lists every program and the radio it needs.

# Installing from Source

These steps build the blocks for GNU Radio 3.10 on Ubuntu 22.04, 24.04 or 26.04.

On an older computer, use an older version:
- GNU Radio 3.8 (Ubuntu 20.04): the `gr38` branch, with [these steps](https://wvurail.org/dspira-lessons/gr_radio_astro_Installation_Ubuntu20)
- GNU Radio 3.7: the `gr37-maint` branch

1. Install GNU Radio, the build tools and the SDR drivers:
   ```sh
   sudo apt-get update
   sudo apt-get install gnuradio-dev gr-osmosdr airspy git cmake build-essential pkg-config libboost-all-dev libgmp-dev liborc-0.4-dev libsndfile1-dev python3-dev python3-numpy python3-h5py python3-ephem pybind11-dev python3-pybind11
   ```
2. Clone the repository, then build and install it:
   ```sh
   git clone https://github.com/WVURAIL/gr-radio_astro.git
   cd gr-radio_astro
   cmake -S . -B build
   cmake --build build
   sudo cmake --install build
   sudo ldconfig
   ```
3. Check that Python finds the blocks:
   ```sh
   python3 -c "from gnuradio import radio_astro; print(radio_astro.__file__)"
   ```
   The blocks then appear in GNU Radio Companion under `radio_astro`.

## Drivers for other radios

The steps above cover Airspy and RTL-SDR radios. Some programs need one more driver.

**LimeSDR:**
```sh
sudo apt-get install gr-limesdr
```

**PlutoSDR,** on Ubuntu 26.04:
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

**SDRplay:** install the [SDRplay API](https://www.sdrplay.com/api/) first, then build [gr-sdrplay3](https://github.com/fventuri/gr-sdrplay3):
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


<a name="running-from-a-bootable-usb-flash-drive-with-preinstalled-software"></a>

# Running from a USB flash drive with the software installed

[Instructions to set up a persistent USB flash drive with preinstalled software are here](https://rail.wvu.edu/dspira/Install_Ubuntu_spectrometer_onFlashdrive)

---- 
The Raspberry Pi image below is from 2021 and has GNU Radio 3.8.

# Installing on a Raspberry Pi

## Supported Raspberry Pi Devices

*All devices must have RAM greater than 4GB*
1. Raspberry Pi 4 Model B
2. Raspberry Pi 400


<a name="installing-ubuntu-image-with-radio-astronomy-preinstalled--on-a-raspberry-pi"></a>

## Installing the Ubuntu image with radio astronomy software on a Raspberry Pi
This image requires a minimum of 16GB of space on the SD card. 
1. Download the image [here](https://drive.google.com/file/d/1KzfgMEwgwTTZUaCeNR5kRgLj9MfMKyAh/view?usp=sharing)
2. Unzip the `.zip` file.
3. Use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) to install this image. 
   1. Insert SD card into your card reader on your computer
   2. Open Raspberry Pi imager.
   3. Click `Choose OS`, and choose `Use Custom`. 
   4. Select the correct image file downloaded in step 1 and 2 from your system.
   5. Click `Choose storage` and select your inserted SD card.
   6. Click write. 
   7. More info [here](https://www.raspberrypi.com/documentation/computers/getting-started.html) and a [video](https://www.youtube.com/watch?v=ntaXWS8Lk34) 
4. Insert SD card to Raspberry Pi and power it up.
5. The default user name is `pi`, with password `raspberry`. Change the password after first boot. 
