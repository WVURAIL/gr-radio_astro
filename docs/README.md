# gr-radio_astro

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.14583456.svg)](https://doi.org/10.5281/zenodo.14583456)


This package provides GNUradio OOT modules and `grc` flowgraphs that facilates Radio Astronomy Observations with software defined radio devices.

There are two flavors of this projects:

1. NSF Integrate and Detect softwares that allow for HI measurements and also event detections from cosmic ray detections, developed by Dr. Glen Langston. See [here](https://github.com/WVURAIL/gr-radio_astro/wiki/Nsf-gr-radio_astro) and the [lightwork memo series](https://wvurail.org/lightwork/) for more details. 
2. DSPIRA software developed for and by High School Teachers part of the [NSF funded RET program called Digital Signal Processing in Radio Astronomy (DSPIRA)](https://www.nsf.gov/awardsearch/show-award/?AWD_ID=1611114) at WVU university from the summers of 2017 to 2021. For more details visit the [webpage](https://wvurail.org/dspira-lessons/about/) and the companion website called [dspira-lessons](https://wvurail.org/dspira-lessons/) that has lessons, guides and more material help one to use radio astronomy in a high school classroom. This material is designed by the High School teachers part of this program. 

# Installing from Source

These steps build the blocks for GNU Radio 3.10 on Ubuntu 22.04, 24.04 or 26.04.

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


# Running from a bootable USB Flash Drive with preinstalled software:

[Instructions to set up a persistent USB flash drive with preinstalled software are here](https://rail.wvu.edu/dspira/Install_Ubuntu_spectrometer_onFlashdrive)

---- 
The Raspberry Pi image below is from 2021 and has GNU Radio 3.8.

# Installing on a Raspberry Pi. 

## Supported Raspberry Pi Devices

*All devices must have RAM greater than 4GB*
1. Raspberry Pi 4 Model B
2. Raspberry Pi 400


## Installing Ubuntu image with radio astronomy preinstalled  on a Raspberry Pi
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
