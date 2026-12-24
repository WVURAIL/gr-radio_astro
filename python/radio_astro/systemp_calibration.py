#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2020 DSPIRA.
#
# This is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3, or (at your option)
# any later version.
#
# This software is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this software; see the file COPYING.  If not, write to
# the Free Software Foundation, Inc., 51 Franklin Street,
# Boston, MA 02110-1301, USA.
#


import numpy as np
from ._spectrum_file import channel_frequencies, write_spectrum
from gnuradio import gr


class systemp_calibration(gr.sync_block):
    """
    Smooth and calibrate spectra with a hot and a cold reference.

    Out 0 is the spectrum, out 1 the gain and out 2 the system temperature. The
    gain and the system temperature are updated by each hot or cold spectrum.
    The system temperature is one number, the median over the spectrum.

    The input signal is denoised using 2 methods:
       1. Noise spikes are replaced by the median of the channels around them.
       2. The spectrum is smoothed with a Gaussian window.

    Args:
        vec_length: number of channels in a spectrum
        collect: "nocal" for smoothed spectra, "cal" for calibrated spectra in
            kelvin, "hot" and "cold" to take the hot reference (300 K) and the
            cold one (10 K), "nocal_nofilter" for the spectra as they come
        samp_rate: sample rate, which is the width of the spectrum, in Hz
        freq: center frequency in Hz
        prefix: folder and start of the file name
        spectrumcapture_toggle: "True" to save the next spectrum as a CSV file
        clip_toggle: "True" to set the outer 10 percent on each side to zero in
            the "nocal" and "cal" spectra
        az, elev, location: text for the file name
    """
    def __init__(self, vec_length, collect, samp_rate, freq, prefix, spectrumcapture_toggle, clip_toggle, az, elev, location):
        gr.sync_block.__init__(self,
            name="systemp_calibration",
            in_sig=[(np.float32, int(vec_length))],
            out_sig=3*[(np.float32, int(vec_length))])
        
        self.vec_length = int(vec_length)
        self.collect = collect
        self.samp_rate = samp_rate
        self.freq = freq
        self.prefix = prefix
        self.spectrumcapture_toggle = False
        self.clip_toggle = clip_toggle
        self.az = az
        self.elev = elev
        self.location = location

         # Define vectors and constants:
        self.spectrum = np.zeros(vec_length)
        self.filtered_out0 = np.ones(vec_length)
        self.filtered_spike = np.ones(vec_length)
        self.hot = 2*np.ones(vec_length)   
        self.cold = 1*np.ones(vec_length)
        self.gain = np.ones(vec_length)
        self.tsys = 50*np.ones(vec_length)
        self.thot = 300
        self.tcold = 10
        self.a = np.zeros(self.vec_length)
        self.x = np.zeros(vec_length)

        self.Nclip_lo = self.Nclip_hi = round(0.1*self.vec_length)
        self.spectrum_mask_full = np.ones(vec_length)
        self.spectrum_mask_clipped = np.ones(vec_length)
        self.spectrum_mask_clipped[:self.Nclip_lo] = 0
        self.spectrum_mask_clipped[vec_length - self.Nclip_hi:] = 0

        self.set_frequencies()

        # To do a gaussian smoothing to the data, assign values to the gaussian kernal.
        # Note: The parameter k defines the size of the window used in smoothing; "fwhm" defines the width of the gaussian fit.
        # For the hot and cold calibrations, the spectrum has no peaks in the region of interest; so set k_cal larger: k = 50.
        # For the data spectrum, set k smaller: k_spec = 8, to preserve the peak features.
        
        self.k_spike = 10       # defines the range of values to take median average over for removing noise spikes
        
        # CALCULATE GAUSSIAN SMOOTHING COEFFICIENTS
        # Each data point will be smoothed by taking an average of +/- k points surrounding the point; the average is a weighted Gaussian average
        #1. HOT & COLD CALIBRATIONS
        # k_cal = +/- 50 points surrounding each point
        # FWHM = 1/4 window width (sigma)
        self.k_cal = 50
        self.fwhm_cal = int(self.k_cal/4)
        self.normal_factor_cal = 1/np.sqrt(2*np.pi*self.fwhm_cal**2)
        self.gx_cal = np.arange(-self.k_cal,self.k_cal+1,1)
        self.gauss_window_cal = self.normal_factor_cal*np.exp(-(self.gx_cal**2)/(2*self.fwhm_cal**2))
        self.gauss_window_cal = self.gauss_window_cal/self.gauss_window_cal.sum()

        #2. SPECTRUM SMOOTHING
        # k_spec = +/- 8 points surrounding each point - a narrower window will not shift the peak positions
        # FWHM = 1/4 window width (sigma)
        self.k_spec = 8
        self.fwhm_spec = int(self.k_spec/4)
        self.normal_factor_spec = 1/np.sqrt(2*np.pi*self.fwhm_spec**2)
        self.gx_spec = np.arange(-self.k_spec,self.k_spec+1,1)
        self.gauss_window_spec = self.normal_factor_spec*np.exp(-(self.gx_spec**2)/(2*self.fwhm_spec**2))
        self.gauss_window_spec = self.gauss_window_spec/self.gauss_window_spec.sum()

    def work(self, input_items, output_items):
        count = min(len(input_items[0]), *(len(output) for output in output_items))
        for row in range(count):
            self.a[:] = input_items[0][row]
            self._process_spectrum(*(output[row] for output in output_items))
        return count

    def _process_spectrum(self, out0, out1, out2):
        if self.clip_toggle == "True":
            self.spectrum_mask = self.spectrum_mask_clipped
        else:
            self.spectrum_mask = self.spectrum_mask_full

         # Check if the "collect" Chooser is changed. If "hot" or "cold" are selected, the Gain and Tsys are updated.
         # The collect variable is selected in the .grc program, as follows:
         #  "cal" = calibrated spectrum
         #  "hot" = spectrum stored in the hot[] array, used for calculating the gain and Tsys.
         #  "cold" = spectrum stored in the cold[] array, used for calculating the gain and Tsys.
         #  "nocal" = raw spectrum that is smoothed using the spike_smoothing and gauss_smoothing routines
         #  "nocal_nofilter" = raw spectrum
        
        if self.collect == "cal":
            
            self.spike_smoothing()          # This routine removes noise spikes.
            
            self.gauss_smoothing_spec()     # This routine smoothes the data using a Gaussian averaging.

            # The output is calibrated using the gain and Tsys:
            out0[:] = (self.filtered_out0/(self.gain) - self.tsys)*self.spectrum_mask
            self.spectrum[:] = (self.filtered_out0/(self.gain) - self.tsys)*self.spectrum_mask

            # The self.spectrum array is what gets output to the .csv file when the Capture Latest Spectrum button is pressed.

            
        elif self.collect == "hot":
                        
            self.spike_smoothing()          # This routine removes noise spikes.
            
            self.gauss_smoothing_cal()      # This routine smoothes the data using a Gaussian averaging.

            # self.filtered_out0 is the output array resulting from the smoothing routines. This spectrum gets stored in the hot temperature hot[] array.
            self.hot[:] = self.filtered_out0[:]  

            # The displayed output is the filtered, non-calibrated spectrum
            out0[:] = self.filtered_out0
            self.spectrum[:] = self.filtered_out0
            
            # Calculate/update the system gain and temperature arrays.
            self.y = self.hot/self.cold
            self.y[self.y == 1] = 2
            self.tsys = (self.thot - self.y*self.tcold)/(self.y-1)
            self.gain = self.cold/(self.tcold + self.tsys)
            self.gain[self.gain <= 0] = 1
            tm = np.median(self.tsys)
            for i in range(self.vec_length):
                self.tsys[i] = tm
            
        elif self.collect == "cold":

            self.spike_smoothing()          # This routine removes noise spikes.
            
            self.gauss_smoothing_cal()      # This routine smoothes the data using a Gaussian averaging.

            # self.filtered_out0 is the output array resulting from the smoothing routines. This spectrum gets stored in the cold temperature cold[] array.
            self.cold[:] = self.filtered_out0[:]  

            # The displayed output is the filtered, non-calibrated spectrum
            out0[:] = self.filtered_out0
            self.spectrum[:] = self.filtered_out0

            # Calculate/update the system gain and temperature arrays.
 
            self.y  = self.hot/self.cold
            self.y[self.y == 1] = 2
            self.tsys = (self.thot - self.y*self.tcold)/(self.y-1)
            self.gain = self.cold/(self.tcold + self.tsys)
            self.gain[self.gain <= 0] = 1
            tm = np.median(self.tsys)
            for i in range(self.vec_length):
                self.tsys[i] = tm

        elif self.collect == "nocal":
            
            self.spike_smoothing()          # This routine removes noise spikes.
                        
            self.gauss_smoothing_spec()     # This routine smoothes the data using a Gaussian averaging.

            # The output is the smoothed data, but not calibrated. self.filtered_out0 is the output array resulting from the smoothing routines.
            out0[:] = self.filtered_out0*self.spectrum_mask
            self.spectrum[:] = self.filtered_out0*self.spectrum_mask
    
        else:
            out0[:] = self.a[:]
            self.spectrum[:] = self.a[:]

        out1[:] = self.gain
        out2[:] = self.tsys

        if self.spectrumcapture_toggle:
            self.spectrumcapture_toggle = False
            try:
                self.textfilename = write_spectrum(
                    self.prefix, self.location, self.az, self.elev, self.frequencies, self.spectrum)
            except OSError as problem:      # such as a full disk; the flowgraph goes on
                print("Spectrum not saved:", problem)

    def set_frequencies(self):
        self.frequencies = channel_frequencies(self.freq, self.samp_rate, self.vec_length)

        # The channels that give the threshold for noise spikes: 1420.2 MHz to 1420.8 MHz, where the HI
        # peaks might appear, or the middle of the spectrum if it does not reach them.
        threshold_channels = (self.frequencies >= 1420.2e6) & (self.frequencies <= 1420.8e6)
        if not threshold_channels.any():
            threshold_channels = self.spectrum_mask_clipped == 1
        self.threshold_channels = threshold_channels

    def set_freq(self, freq):
        self.freq = freq
        self.set_frequencies()

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.set_frequencies()

    #Check if collect Chooser block or spectrumcapture_toggle are changed:

    def set_collect(self, collect):
        self.collect = collect

    def set_spectrumcapture_toggle(self, spectrumcapture_toggle):
        # A push button sends "True" when it is pressed and "False" when it is released.
        if spectrumcapture_toggle in (True, "True"):
            self.spectrumcapture_toggle = True

    def set_clip_toggle(self, clip_toggle):
        self.clip_toggle = clip_toggle

    def set_az(self, az):
        self.az = az

    def set_elev(self, elev):
        self.elev = elev

    def set_location(self, location):
        self.location = location

    #define SPIKE REMOVAL smoothing function
    def spike_smoothing(self):
        
        # Copy the input data into a simpler array:
        # self.a[:] = self.in0[0,:].copy()

        # Set threshold to 120% of the spectrum average in the threshold channels.
        # Test for data points exceeding the threshhold:   
        self.threshold = 1.2*np.mean(self.a[self.threshold_channels])

            # abovethresh_index = array of indices of data that spike above the threshold
            # Find data points above threshold
            # np.where is a tuple with 2 elements; 
            #       the np.where[0] element of this tuple is an array of the indices satisfying the condition. sfs
            
        self.abovethresh_index = np.asarray(np.where(self.a >self.threshold)[0])
            # Remove any nan's from this array:
        self.abovethresh_index = self.abovethresh_index[~np.isnan(np.asarray(np.where(self.a >self.threshold)[0]))]

        # Copy the input array to be manipulated during spike removal:
        self.filtered_spike[:] = self.a[:]           # np.copy(self.in0[0,:])

        for i in range(self.abovethresh_index.shape[0]):
            # lowerbound = max of either 1 or the signal index, whichever is greater,
            # in case the spike is near the beginning of the array and the value 
            # abovethresh-k_spike < 0.
            # Similarly, upperbound defines the maximum index above which theself.tsys = np.mean(self.tsys[self.k_cal:-self.k_cal])re is no data.

            self.lowerbound = max(1, self.abovethresh_index[i] - self.k_spike)
            self.upperbound = min(self.abovethresh_index[i] + self.k_spike, self.vec_length)

            # Replace spikes with median of +/- k_spike surrounding points. For data near edges, the range is reduced to fit array parameters.
            self.filtered_spike[self.abovethresh_index[i]] = np.median(self.a[self.lowerbound:self.upperbound])


    #define GAUSSIAN SMOOTHING functions
    #   Beyond its first and last channel the spectrum continues as its mirror image, so the outer channels are right too.

    # 1. Smoothing of spectral data. This window covers a narrower range to minimize and artificial shifting of peaks.
    def gauss_smoothing_spec(self):
        # Smooth filtered_spike data array with gaussian average, using the coefficients defined for spectrum data.
        self.filtered_out0 = np.convolve(np.pad(self.filtered_spike, self.k_spec, mode='symmetric'), self.gauss_window_spec, mode='valid')

    #2. Smoothing of hot and cold calibration spectra. This window covers a broader range, where we are assuming the hot
    #   and cold spectra are smooth without peaks.
    def gauss_smoothing_cal(self):
        self.filtered_out0 = np.convolve(np.pad(self.filtered_spike, self.k_cal, mode='symmetric'), self.gauss_window_cal, mode='valid')
