#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2018 Glen Langston, Quiet Skies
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
# HISTORY
# 26Dec22 DJG go on if a calibration file can not be written, make no data folder
# 26Dec22 DJG say when the hot and cold spectra do not fit the frequency, bandwidth or vector length
# 26Dec22 DJG a new start begins a new average, with the data of its first spectrum
# 26Dec22 DJG remove forecast().  With it GNU Radio also averaged old contents of its buffers
# 26Dec22 DJG start a new average after a change of frequency, bandwidth, azimuth or elevation
# 26Dec22 DJG the elevation decides between hot and cold, also when it changes later
# 26Dec22 DJG count from zero, 40 spectra were averaged as 41
# 26Dec22 DJG set_elevation() changed the azimuth of the averages
# 26Dec22 DJG save files with this block's settings, their own duration and sky position
# 26Dec22 DJG go on with the average after saving, not with the sum
# 26Dec22 DJG do not change the input, other blocks read it too
# 26Dec22 DJG show the hot load at receiver + hot load temperature, not 295 K higher
# 26Dec22 DJG a new notes file does not replace the settings of the program
# 26Dec22 DJG use the same channels for the fit with any notes file
# 23Jun01 GIL when subtracting fit, overwrite hot with average of two shorts
# 23May12 GIL shorten integration time and smooth
# 23Mar13 GIL no more np.float()
# 22Feb17 GIL when fitting a baseline average for exactly 5 seconds
# 21Dec02 GIL Update forecast
# 21Jan16 GIL scale save files by nave
# 20Aug16 GIL restore writing hot/cold messages
# 19SEP14 GIL hanning smooth reference in case of subtracting fit
# 19JUN21 GIL more code cleanup
# 19JUN20 GIL subtract baseline from ref.   Integrate ref for 5 seconds
# 19JUN19 GIL subtract baseline from ref.   Integrate ref for 30 seconds
# 19APR29 GIL allow baseline subtracted Tsys
# 19APR08 GIL enforce writing spectra
# 18AUG17 GIL allow note file to have any extension on input
# 18JUN13 GIL remove subtraction of signals
# 18MAY20 GIL code cleanup
# 18APR20 GIL first functioning version
# 18APR11 GIL first functioning version
# 18APR01 GIL initial version

#from __future__ import print_function

import os
import sys
import datetime
import threading
import numpy as np
from gnuradio import gr
import copy
from . import filters, radioastronomy
from .radioastronomy import NSKIP, one_at_a_time

# this block has 5 output spectra:
# 1st is just the input spectrum
# 2nd is average of the input spectra
# 3rd is hot average spectrum
# 4th is cold average spectrum
# 5th is average reference spectrum
NSPEC = 5
AVEFILE = "Ave.ast"
HOTFILE = "Hot.hot"
COLDFILE = "Cold.ast"
REFFILE = "Ref.ast"
# create a small value to prevent NaNs in log10
EPSILON = 0.00001

class calibrated_integration(gr.sync_block):
    """
    Radio Astronomy Integrate.  A single vector stream comes into the block.
        In:  Data stream of spectra
    Several vectors are output:
        Out: Latest Spectrum
             Integrated (average) spectrum
             Integrated Hot load
             Integrated Cold load
             Integrated Reference
        The output streams have different possible calibration unitss.
            Counts (linear)
            Counts (db)
            Kelvins
    Parameters are
    1) Vector length in Channels
    2) Frequency (Hz)
    3) Bandwidth (Hz)
    4) Telescop Azimuth (d)
    5) Telescop Elevation (d)
    6) Integration Type  Integrate or Replace
    7) Observation Type
    8) Count of spectra medianed before input to integrate
    9) Brightness units; one of [Counts (linear), Counts(dB), Kelvins]
    10) Hot load temperature
    11) Cold load temperature
    This block is intended to reduce the downstream CPU load.
    """
    def __init__(self, noteName, observers, vlen, frequency, bandwidth, azimuth,
                 elevation, inttype, obstype, nmedian, units, thot, tcold):
        gr.sync_block.__init__(self,
                               name="calibrated_integration",
                               in_sig=[(np.float32, int(vlen))],  # 1 input spectrum
                               out_sig=[(np.float32, int(vlen)), (np.float32, int(vlen)),
                                        (np.float32, int(vlen)),  # 5 output spectra
                                        (np.float32, int(vlen)), (np.float32, int(vlen))])
        vlen = int(vlen)
        self.vlen = vlen
        self.lock = threading.RLock()    # for one_at_a_time
        self.nintegrate = 0
        self.nskip = 0                   # spectra to leave out after a change
        self.gains = None                # gains of the spectra in the average, for check_gains()
        self.noteName = radioastronomy.find_notes(noteName)
        self.lastfile = ""
        self.obstype = obstype
        self.inttype = inttype
        self.obs = radioastronomy.Spectrum()
        self.obs.read_spec_ast(self.noteName)    # read the parameters
        self.obs.xdata = np.zeros(self.vlen)
        self.obs.ydataA = np.zeros(self.vlen)
        self.obs.ydataB = np.zeros(self.vlen)
        self.shortave = np.zeros(self.vlen)
        self.shortlast = np.zeros(self.vlen)
        self.lasttwo = np.zeros(self.vlen)       # save last two double time
        self.nlast = 0
        self.nshort=0
        self.obs.observer = observers
        self.ave = radioastronomy.Spectrum()
        self.ave.read_spec_ast(self.noteName)    # read the parameters
        self.frequency = frequency
        self.bandwidth = bandwidth
        self.record = radioastronomy.INTWAIT
        self.hot = radioastronomy.Spectrum()
        self.cold = radioastronomy.Spectrum()
        self.ref = radioastronomy.Spectrum()
        # frequency, bandwidth and length of the hot and cold spectra, for check_loads()
        self.hotset = self.coldset = self.checkset = None
        if os.path.isfile(HOTFILE):
            self.hot.read_spec_ast(HOTFILE)
            self.hotset = (self.hot.centerFreqHz, self.hot.bandwidthHz, self.hot.nChan)
            self.hot.ydataA = self.hot.ydataA/self.hot.nave
        else:
            self.hot.read_spec_ast(self.noteName)    # read the parameters
            self.hot.ydataA = self.hot.ydataA/self.hot.nave
        if os.path.isfile(COLDFILE):
            self.cold.read_spec_ast(COLDFILE)
            self.coldset = (self.cold.centerFreqHz, self.cold.bandwidthHz, self.cold.nChan)
            self.cold.ydataA = self.cold.ydataA/self.cold.nave
        else:
            self.cold.read_spec_ast(self.noteName)    # read the parameters
            self.cold.ydataA = self.cold.ydataA/self.cold.nave
        if os.path.isfile(REFFILE):
            self.ref.read_spec_ast(REFFILE)
            self.ref.ydataA = self.ref.ydataA/self.ref.nave
        else:
            self.ref.read_spec_ast(self.noteName)    # read the parameters
            self.ref.ydataA = self.ref.ydataA/self.ref.nave
        if self.obs.nChan != vlen:
            self.update_len(self.obs)
        if self.ave.nChan != vlen:
            self.update_len(self.ave)
        if self.hot.nChan != vlen:
            self.update_len(self.hot)
        if self.cold.nChan != vlen:
            self.update_len(self.cold)
        if self.ref.nChan != vlen:
            self.update_len(self.ref)
        now = datetime.datetime.utcnow()
        self.startutc = now
        self.stoputc = now
        self.obs.utc = now
        self.printutc = now
        self.refutc = now
        self.refinterval = 1.    # update ref-fit often
        self.printinterval = 5.  # print averages every few seconds
        n32 = int(self.vlen/32)  # make an array of indices for baseline fitting
        # set baseline regiom for fitting
        xa = np.arange(n32)+(4*n32)
        xb = np.arange(n32)+(n32*25)        
        self.xfit = np.concatenate((xa,xb))      # indicies for fit 
        self.xindex = np.arange(self.vlen)       # array of integers
        self.yfit = self.obs.ydataA[self.xfit]   # sub-array of fittable data
        self.allchan  = np.array(list(range(self.vlen)))
        print('Setup File       : %s' % (self.noteName))
        self.read_notes(self.obs)                # read the parameters
        self.obs.observer = observers
        self.read_notes(self.ave)                # read the parameters
        print("Observer Names   : %s " % (self.obs.observer))
        self.obstypes = list(range(radioastronomy.NOBSTYPES))
        self.intstatus = list(range(radioastronomy.NINTTYPES))
        self.set_frequency(frequency)
        self.set_bandwidth(bandwidth)
        self.set_azimuth(azimuth)
        self.set_elevation(elevation)
        self.set_inttype(inttype)
        self.set_obstype(obstype)
        self.set_units(units)
        self.set_nmedian(nmedian)
        self.set_thot(thot)
        self.set_tcold(tcold)
        self.epsilons = np.full(self.vlen, EPSILON)
        self.nskip = 0                           # all spectra from here on are new

    def read_notes_file(self, spectrum):
        """
        Read the notes file into a spectrum. Return False if there is a mistake in it.
        People edit it by hand, and a mistake must not stop the program
        """
        try:
            spectrum.read_spec_ast(self.noteName)
        except (ValueError, IndexError) as error:
            print("There is a mistake in the notes file %s: %s" % (self.noteName, error))
            return False
        return True

    def read_notes(self, spectrum):
        """
        Read the notes file for the values that only the recording block sets, such as the gains.
        This block's own settings stay, the file can have older ones
        """
        now = copy.copy(self.obs)
        self.read_notes_file(spectrum)
        spectrum.nSpec = 1                       # make sure we're working with spectra
        spectrum.nTime = 0                       # not events
        spectrum.nSamples = 0
        spectrum.nChan = self.vlen
        spectrum.refChan = self.vlen/2.
        spectrum.observer = now.observer
        spectrum.centerFreqHz = now.centerFreqHz
        spectrum.bandwidthHz = now.bandwidthHz
        spectrum.telaz = now.telaz
        spectrum.telel = now.telel
        spectrum.nmedian = now.nmedian

    def check_gains(self):
        """
        Start a new average if a gain changed. Only the notes file has the gains of the receiver
        """
        notes = radioastronomy.Spectrum()
        if not self.read_notes_file(notes):
            return False
        gains = [float(gain) for gain in notes.gains]
        changed = gains != self.gains
        if changed:
            self.gains = gains
            self.nskip = NSKIP
        return changed

    def update_len(self, spectrum):
        """
        Update the length of the output vectors
        """
        spectrum.ydataA = np.zeros(self.vlen)
        spectrum.ydataB = np.zeros(self.vlen)
        spectrum.xdata = np.zeros(self.vlen)
        spectrum.nChan = self.vlen
        spectrum.refChan = self.vlen/2.
        n32 = int(self.vlen/32)  # make an array of indices for baseline fitting
        xa = np.arange(n32)+(4*n32)
        xb = np.arange(n32)+(n32*25)        
        self.xfit = np.concatenate((xa,xb))      # indicies for fit 
        self.xindex = np.arange(self.vlen)       # array of integers
        self.yfit = self.obs.ydataA[self.xfit]   # sub-array of fittable data
        self.allchan  = np.array(list(range(self.vlen)))
        self.shortave = np.zeros(self.vlen)
        self.shortlast = np.zeros(self.vlen)
        self.nshort=0
        self.nlast=0

    @one_at_a_time
    def set_frequency(self, frequency):
        """
        Update the observing center frequency
        """
        if self.obs.centerFreqHz != float(frequency):
            self.nskip = NSKIP
        self.obs.centerFreqHz = float(frequency)
        self.ref.centerFreqHz = float(frequency)
        self.ave.centerFreqHz = float(frequency)
        self.hot.centerFreqHz = float(frequency)
        self.cold.centerFreqHz = float(frequency)
        deltaNu = self.obs.bandwidthHz/float(self.vlen)
        n0 = self.obs.centerFreqHz - (self.obs.bandwidthHz/2.)
        nu = n0
        print("Setting Frequency: %10.0f Hz" % (self.obs.centerFreqHz))
        nx = len( self.obs.xdata)
        if nx != self.vlen:
            self.update_len(self.obs)
        for iii in range(self.vlen):
            self.obs.xdata[iii] = nu
            nu = nu + deltaNu

    @one_at_a_time
    def set_bandwidth(self, bandwidth):
        """
        Set the observing bandwidth
        """
        if self.obs.bandwidthHz != float(bandwidth):
            self.nskip = NSKIP
        self.obs.bandwidthHz = float(bandwidth)
        self.ave.bandwidthHz = float(bandwidth)
        self.hot.bandwidthHz = float(bandwidth)
        self.cold.bandwidthHz = float(bandwidth)
        self.ref.bandwidthHz = float(bandwidth)
        deltaNu = self.obs.bandwidthHz/float(self.vlen)
        n0 = self.obs.centerFreqHz - (self.obs.bandwidthHz/2.)
        nu = n0
        if len(self.ave.xdata) != self.vlen:
            self.update_len(self.ave)
        if len(self.hot.xdata) != self.vlen:
            self.update_len(self.hot)
        if len(self.cold.xdata) != self.vlen:
            self.update_len(self.cold)
        if len(self.ref.xdata) != self.vlen:
            self.update_len(self.ref)
        print("Setting Bandwidth: %10.0f Hz" % (self.obs.bandwidthHz))
        for iii in range(self.vlen):
            self.obs.xdata[iii] = nu
            self.ave.xdata[iii] = nu
            self.hot.xdata[iii] = nu
            self.cold.xdata[iii] = nu
            self.ref.xdata[iii] = nu
            nu = nu + deltaNu

    @one_at_a_time
    def set_azimuth(self, azimuth):
        """
        Record the Telescope Azimuth for coordinate calculations
        """
        if self.obs.telaz != float(azimuth):
            self.nskip = NSKIP
        self.obs.telaz = float(azimuth)
        self.ave.telaz = self.obs.telaz
        self.hot.telaz = self.obs.telaz
        self.cold.telaz = self.obs.telaz
        self.ref.telaz = self.obs.telaz
        print("Setting Azimuth  : %6.1f d" % (self.obs.telaz))

    @one_at_a_time
    def set_elevation(self, elevation):
        """
        Record the Telescope Elevation for coordinate calculations
        """
        if self.obs.telel != float(elevation):
            self.nskip = NSKIP
        self.obs.telel = float(elevation)
        self.ave.telel = self.obs.telel
        self.hot.telel = self.obs.telel
        self.cold.telel = self.obs.telel
        self.ref.telel = self.obs.telel
        print("Setting Elevation: %6.1f d" % (self.obs.telel))
        # above the horizon is cold, below is hot
        if self.obstype == radioastronomy.OBSHOT or self.obstype == radioastronomy.OBSCOLD:
            self.set_obstype(self.obstype)

    @one_at_a_time
    def set_nmedian(self, nmedian):
        """
        save the number of spectra averaged before input
        Used to estimate the total observing time
        """
        nmedian = int(nmedian)
        self.obs.nmedian = nmedian
        self.ave.nmedian = nmedian
        self.hot.nmedian = nmedian
        self.cold.nmedian = nmedian
        self.ref.nmedian = nmedian
        print('Median Count     : %d' % (self.obs.nmedian))
        t = self.obs.nmedian * self.vlen / self.obs.bandwidthHz
        print('Average time     : %8.3f s' % (t))

    def get_setup(self):
        """
        Return the name of the file used to setup the observations
        """
        return self.noteName

    @one_at_a_time
    def set_setup(self, noteName):
        """
        Record the name of the spectrum file used for setup, then read values
        """
        self.noteName = radioastronomy.find_notes(noteName)
        self.read_notes(self.obs)                # read the parameters

    @one_at_a_time
    def set_obstype(self, obstype):
        """
        Update the observing type, one of Survey, Wait, Cold, Hot or Ref
        """
        self.obstype = int(obstype)
        if obstype == radioastronomy.OBSHOT or obstype == radioastronomy.OBSCOLD:
            if self.obs.telel > 0.:
                self.obstype = radioastronomy.OBSCOLD
            else:
                self.obstype = radioastronomy.OBSHOT
        print("Observation Type : %s " % (radioastronomy.obslabels[self.obstype]))

    @one_at_a_time
    def set_inttype(self, inttype):
        """
        Update the recording integration type, one of WAIT, RECORD or Save
        """
        self.inttype = int(inttype)
        self.check_gains()
        print("Integration Type : %s" % (radioastronomy.intlabels[self.inttype]))
        
    @one_at_a_time
    def set_observers(self, observers):
        """
        Save the name of the observers to give credit
        """
        observers = str(observers)
        self.obs.observer = observers
        self.ave.observer = observers
        self.ref.observer = observers
        self.cold.observer = observers
        self.hot.observer = observers
        print("Observers : %s " % ( self.obs.observer))

    def set_units(self, units):
        """
        Set the type of calibration desired for plotting
        """
        if type(units) is int:
            self.units = int(units)
        else:
            self.units = 0
        print("Units     : %s" % (radioastronomy.unitlabels[self.units]))

    def set_tcold(self, tcold):
        """
        Set the estimated cold load temperature in Kelvins
        """
        tcold = float(tcold)
        if tcold < 3.:
            tcold = 3.
        self.tcold = tcold
        print("T_cold    : %7.2f" % (self.tcold))

    def set_thot(self, thot):
        """
        Set the estimated hot load temperature in Kelvins (usually 295 K)
        """
        thot = float(thot)
        if thot < 50.:
            thot = 295.
        self.thot = thot
        print("T_hot     : %7.2f " % (self.thot))

    def set_record(self, record):
        """
        Set the recording state; update counters
        """
        record = int(record)
        now = datetime.datetime.utcnow()
        self.obs.writecount = 0
        strnow = now.isoformat()
        parts = strnow.split('.')
        strnow = parts[0]
        if record == radioastronomy.INTWAIT:
            print("Stop  Averaging  : %s " % ( strnow))
            self.stoputc = now
        # only restart averaging if not in averaging state
        elif self.record == radioastronomy.INTWAIT:
            print("Start Averaging  : %s " % ( strnow))
            self.startutc = now
        self.record = int(record)

    def get_record(self):
        """
        Return the record status
        """
        return self.record

    def get_obstype(self):
        """
        Return the observation type
        """
        return self.obstype

    def write_spec(self):
        """
        If writing a spectrum to a save file
        """
        strnow = self.obs.utc.isoformat()
        datestr = strnow.split('.')
        daypart = datestr[0]
        yymmdd = daypart[2:19]
        
        # distinguish hot load and regular observations
        if self.obstype == radioastronomy.OBSREF:
            outname = yymmdd + '.tst'
        else:
            if self.obs.telel > 0:
                outname = yymmdd + '.ast'
            else:
                outname = yymmdd + '.hot'
            #remove : from time
        outname = outname.replace(":", "")
                
        self.obs.writecount = self.obs.writecount + 1
        self.obs.save_file(radioastronomy.make_folder(self.obs.datadir), outname, replace=False)

    def check_loads(self):
        """
        Kelvins need a hot and a cold spectrum taken with the settings of now.  If not, say so once
        """
        now = (self.obs.centerFreqHz, self.obs.bandwidthHz, self.vlen)
        if self.checkset != now and (self.hotset != now or self.coldset != now):
            print("! Take a hot load and a cold sky spectrum with this frequency and bandwidth.")
            print("! Until then the Kelvins are wrong.")
        self.checkset = now

    def compute_thotcold(self, yv, hv, cv, thot, tcold):
        """ 
        compute_tsky() compute an array of calibrated spectra assuming hot, cold obs.
        The inputs are:
        yv      spectrum to calibrate (raw counts).  This is also the cold lod spectrum
        hv      spectrum of hot load (raw counts).
        cv      cold sky spectrum (raw counts).
        thot    Hot load temperature in Kelvins (usually between 275. an 300 K
        tcold   Cold load temperature in Kelvins (usually between 10 and 100 K
        """
        nData = self.vlen

        tsys = np.zeros(nData)      # initialize arrays with zeros
        Y = np.zeros(nData)        
        # For full Temp calibration, a spectrum taken at high elevation away from 
        # The galactic plan is used.   For this program the cold spectrum must be
        # the spectrum being calibrated.   See the M command for comparision
        # comput the cold/hot ratio
        Y = hv/cv                       # Y is ratio of hot data to cold data
        YM1 = Y - 1.                    # Y minus 1
        YM1 = np.maximum(YM1, self.epsilons)  # avoid divide by zero

        # the cold, receiver, temperature is this function
        tsys = (thot - (Y * tcold))/YM1
    
        n6 = int(nData/6)
        n56 = 5*n6

        tsysmedian = np.median(tsys[n6:n56])

        tsky = np.zeros(nData)    # initialize arrays

        # The system gain Sgain is computed assuming a tsys is the cold load
        Sgain = np.full(nData, (tsysmedian+thot))/hv
        # scale the observed instensity in counts to Kelvins.
        tsky = Sgain * yv

        return tsky, tsysmedian

    @one_at_a_time
    def start(self):
        """
        GNU Radio calls this when the flowgraph starts, also after a pause.  Start a new average
        """
        self.nintegrate = 0
        self.ave.ydataB = np.zeros(self.vlen)
        self.startutc = None                 # known when the first spectrum arrives
        return True

    @one_at_a_time
    def work(self, input_items, output_items):
        """
        Work averages all input vectors and outputs one vector for each N inputs
        """
        inn = input_items[0]
        # get the number of input vectors
        nv = len(inn)          # number of vectors in this port
        spec = inn[0]          # first input vector
        li = len(spec)          # length of first input vector
        ncp = min(li, self.vlen)  # don't copy more required (not used)
        n6 = int(ncp/6)
        n56 = 5*n6
        
        if li != self.vlen:
            print('spectrum length changed! %d => %d' % (self.vlen, li))
            self.vlen = li
            self.obs.xdata = np.zeros(li)
            self.obs.ydataA = np.zeros(li)
            self.obs.ydataB = np.zeros(li)
            self.set_frequency(self.obs.centerFreqHz)
            self.set_bandwidth(self.obs.bandwidthHz)
            return 1

        # define output vectors
        out = output_items[0]
        ave = output_items[1]
        hot = output_items[2]
        cold = output_items[3]
        ref = output_items[4]

        nout = 0
        for i in range(nv):
            now = datetime.datetime.utcnow()
            # copy the spectrum.  GNU Radio reuses its buffers, and other blocks read them too
            spec = np.array(inn[i], dtype=float)
            # deal with average state
            if self.inttype == radioastronomy.INTWAIT or self.nskip > 0:
                self.ave.ydataB = np.array(spec)
                self.nintegrate = 1
                self.ave.ydataA = np.array(spec)
                self.startutc = now
                self.obs.utc = now
                self.obs.count = self.obs.nmedian
                if self.nskip > 0:                 # older data, start a new average without it
                    self.nskip = self.nskip - 1
                    self.nintegrate = 0
                    self.ave.ydataB = np.zeros(self.vlen)
            else: # else averaging and maybe writing
                if self.startutc is None:          # the data of this spectrum came in just before
                    dt = self.obs.nmedian * self.vlen / self.obs.bandwidthHz
                    self.startutc = now - datetime.timedelta(seconds=(nv - i)*dt)
                self.ave.ydataB = self.ave.ydataB + spec
                self.nintegrate = self.nintegrate + 1
                oneovern = 1./float(self.nintegrate)
                self.ave.ydataA = oneovern*self.ave.ydataB
                # total number of spectra averaged 
                # is the number medianed times the number averaged
                self.ave.count = self.obs.nmedian*self.nintegrate
                self.ave.utc, duration = radioastronomy.aveutcs(self.startutc, now)
                self.ave.durationSec = duration
                # only record aveaged spectra
                # now, if updating hot, cold or references spectra
                # if saving files, must reload any configuration changes updated by the sinks
                check = (self.nintegrate > 1) and (self.nintegrate % 20 == 1)
                if check and self.check_gains():
                    check = False                  # this average has spectra of both gains
                dosave = check and (self.inttype == radioastronomy.INTSAVE)
                if dosave:
                    if self.obstype == radioastronomy.OBSHOT:
                        self.read_notes(self.hot)    # read the parameters 
                    elif self.obstype == radioastronomy.OBSCOLD:
                        self.read_notes(self.cold)    # read the parameters 
                    elif self.obstype == radioastronomy.OBSREF:
                        self.read_notes(self.ref)    # read the parameters 
                if self.obstype == radioastronomy.OBSHOT:
                    self.hot.ydataA = np.maximum(self.ave.ydataA[0:self.vlen], self.epsilons[0:self.vlen])
                    self.hot.nave = self.nintegrate
                    self.hot.count = self.ave.count
                    self.hot.utc = self.ave.utc
                    self.hot.durationSec = self.ave.durationSec
                    self.hot.ydataA[0:1] = self.hot.ydataA[2]
                    self.hotset = (self.obs.centerFreqHz, self.obs.bandwidthHz, self.vlen)
                elif self.obstype == radioastronomy.OBSCOLD:
                    self.cold.ydataA = np.maximum(self.ave.ydataA[0:self.vlen], self.epsilons[0:self.vlen])
                    self.cold.nave = self.nintegrate
                    self.cold.count = self.ave.count
                    self.cold.utc = self.ave.utc
                    self.cold.durationSec = self.ave.durationSec
                    self.cold.ydataA[0:1] = self.cold.ydataA[2]
                    self.coldset = (self.obs.centerFreqHz, self.obs.bandwidthHz, self.vlen)
                elif self.obstype == radioastronomy.OBSREF:
                    self.ref.ydataA = np.maximum(self.ave.ydataA[0:self.vlen], self.epsilons[0:self.vlen])
                    self.ref.nave = self.nintegrate
                    self.ref.count = self.ave.count
                    self.ref.utc = self.ave.utc
                    self.ref.durationSec = self.ave.durationSec
                    self.ref.ydataA[0:1] = self.ref.ydataA[2]

# if writing files, reduce write rate
                if dosave:
                    lastfile = ""
                    if self.obstype == radioastronomy.OBSHOT:
                        self.hot.ydataA = np.maximum(self.ave.ydataB[0:self.vlen], self.epsilons[0:self.vlen])
                        self.hot.ydataA[0:1] = self.hot.ydataA[2]
                        self.hot.azel2radec()
                        if self.hot.save_file("./", HOTFILE):
                            lastfile = HOTFILE
                        self.hot.ydataA = self.hot.ydataA/self.hot.nave      # the plots show averages
                    elif self.obstype == radioastronomy.OBSCOLD:
                        self.cold.ydataA = np.maximum(self.ave.ydataB[0:self.vlen], self.epsilons[0:self.vlen])
                        self.cold.ydataA[0:1] = self.cold.ydataA[2]
                        self.cold.azel2radec()
                        if self.cold.save_file("./", COLDFILE):
                            lastfile = COLDFILE
                        self.cold.ydataA = self.cold.ydataA/self.cold.nave
                    elif self.obstype == radioastronomy.OBSREF:
                        self.ref.ydataA = np.maximum(self.ave.ydataB[0:self.vlen], self.epsilons[0:self.vlen])
                        self.ref.ydataA[0:1] = self.ref.ydataA[2]
                        self.ref.azel2radec()
                        if self.ref.save_file("./", REFFILE):
                            lastfile = REFFILE
                        self.ref.ydataA = self.ref.ydataA/self.ref.nave
                    if lastfile != "" and self.lastfile != lastfile:
                        print("Wrote %s " % ( lastfile))
                        self.lastfile = lastfile
                if self.inttype != radioastronomy.INTSAVE:
                    self.lastfile = ""

            # after flip, the first couple channels are anomoulusly large
            spec[0:1] = spec[2]
            self.ave.ydataA[0:1] = self.ave.ydataA[2]
            self.ave.nave = self.nintegrate
            # since the data rate should be low, nout will usually be 0
            # have all spectra, decide plot format
            if self.units == radioastronomy.UNITCOUNTS:
                out[nout] = spec
                ave[nout] = self.ave.ydataA
                hot[nout] = self.hot.ydataA
                cold[nout] = self.cold.ydataA
                ref[nout] = self.ref.ydataA
            elif self.units == radioastronomy.UNITDB:
                spec = np.maximum(spec, self.epsilons)
                self.ave.ydataA = np.maximum(self.ave.ydataA, self.epsilons)
                out[nout] = 10. * np.log10(spec)
                ave[nout] = 10. * np.log10(self.ave.ydataA)
                hot[nout] = 10. * np.log10(np.maximum(self.hot.ydataA, self.epsilons))
                cold[nout] = 10. * np.log10(np.maximum(self.cold.ydataA, self.epsilons))
                ref[nout] = 10. * np.log10(np.maximum(self.ref.ydataA, self.epsilons))
            else:           # else need Kelvins
                self.check_loads()
                hv = self.hot.ydataA[0:self.vlen] 
                hv = np.maximum(hv, self.epsilons[0:self.vlen])
                cv = self.cold.ydataA[0:self.vlen]
                cv = np.maximum(cv, self.epsilons[0:self.vlen])
                yv = self.ave.ydataA[0:self.vlen]
                yv = np.maximum(yv, self.epsilons[0:self.vlen])
                # compute Kelvings per count factor
                tsys, trx = self.compute_thotcold(yv, hv, cv, self.thot, self.tcold)
                TSYS = trx + self.thot
                # now compute center scalar value
                oneoverhot = np.full(self.vlen, 1.)
                oneoverhot = oneoverhot / hv
                # compute short term Tsys value
                outs = TSYS * spec * oneoverhot
                aves = tsys
                hot[nout] = np.full(self.vlen, TSYS)
                colds = TSYS * self.cold.ydataA * oneoverhot
                cold[nout] = TSYS * self.cold.ydataA * oneoverhot
                refs = TSYS * self.ref.ydataA * oneoverhot

                # subtracting a baseline
                if self.units == radioastronomy.UNITBASELINE:
                    # select the channels at the edges
                    self.yfit = outs[self.xfit]
                    thefit = np.polyfit( self.xfit, self.yfit, 1)
                    outs = outs - ((self.xindex*thefit[0]) + thefit[1])
                    # now subtract fit from average
                    self.yfit = aves[self.xfit]
                    thefit = np.polyfit( self.xfit, self.yfit, 1)
                    aves = aves - ((self.xindex*thefit[0]) + thefit[1])
                    # now subtract fit from cold
                    self.yfit = colds[self.xfit]
                    thefit = np.polyfit( self.xfit, self.yfit, 1)
                    colds = colds - ((self.xindex*thefit[0]) + thefit[1])
                    # if subtracting fit, change reference role to
                    # short duration average; must recalculate
                    if self.nshort <= 0:
                        self.shortave = spec
                        self.nshort = 1
                    else:
                        self.shortave = self.shortave + spec
                        self.nshort = self.nshort + 1
                    # if time to plot short sum.
                    dt = now - self.refutc
                    # recompute the short average 
                    if dt.total_seconds() > self.refinterval and \
                        self.nshort > 100:
                        # keep previous average 
                        self.lasttwo = self.shortlast
                        # now recalculate
                        oneovern = 1./float(self.nshort)
                        self.shortlast = oneovern * self.shortave
                        self.shortlast = TSYS * self.shortlast * oneoverhot
                        # median filter smooth
                        temps = filters.median(self.shortlast,2)

                        # fit the baseline
                        self.yfit = temps[self.xfit]
                        thefit = np.polyfit( self.xfit, self.yfit, 1)
                        # subtract the baseline
                        temp2s = temps - ((self.xindex*thefit[0]) + thefit[1])
                        
                        refs = filters.smooth( temp2s, 2)
                
                        # will show last short reference until next is ready
                        self.shortlast = refs
                        # reuse hot for fit
                        hot[nout] = 0.5 * (refs + self.lasttwo)
                        # keep number last averaged for print
                        self.nlast = self.nshort
                        self.nshort = 0   # restart sum on next cycle
                        self.refutc = now
                    else:
                        refs = self.shortlast
                        hot[nout] = 0.5 * (refs + self.lasttwo)
                # end if subtracting baseline
                out[nout] = outs
                ave[nout] = aves
                ref[nout] = refs
                cold[nout] = colds
            # completed calibration, update count of output vectors
            nout = nout + 1

            self.stoputc = now
            dt = now - self.printutc

            # if time to print
            if dt.total_seconds() > self.printinterval:
                strnow = now.isoformat()
                datestr = strnow.split('.')
                daypart = datestr[0]
                yymmdd = daypart[2:19]
                avespec = ave[0]
                avespec = avespec[n6:n56]
                vmin = min(avespec)
                vmax = max(avespec)
                vmed = np.median(avespec)

                label = radioastronomy.unitlabels[self.units]
                if self.units == radioastronomy.UNITBASELINE:
                    print("New Ref (%d)\n" % (self.nlast))
                if self.units == 0:
                    print("%s Max %9.3f Min: %9.3f Median: %9.3f %s " % (yymmdd, vmax, vmin, vmed, label))
                elif self.units == 1:
                    print("%s Max %9.3f Min: %9.3f Median: %9.3f %s " % (yymmdd, vmax, vmin, vmed, label))
                else: 
                    print("%s Max %9.1f Min: %9.1f Median: %9.1f %s " % (yymmdd, vmax, vmin, vmed, label))
                sys.stdout.write("\033[F")
                self.printutc = now
        # end for all input vectors
        return nout
    # end calibrated_integration()


