#Python 
"""
Class defining a Radio Frequency Spectrum
Includes reading and writing ascii files
HISTORY
26Dec22 DJG save_file() goes on if a file can not be written and does not replace an earlier one
26Dec22 DJG write 7 digits of each intensity, very weak spectra were all zeros
26Dec22 DJG notes files can be in another folder and can have more than one dot in their names
26Dec22 DJG positions need ephem, PyAstronomy does not help
26Dec22 DJG read all values that are written, such as TELSIZEAM; the notes files lost them
26Dec22 DJG read LST in degrees, use the angles file of this package
26Dec22 DJG read files with two spectra, write the channel width of this spectrum as DeltaX
21Dec21 GIL remove extra print(), fix ephem help
21Oct26 GIL merge in separating header from the data 
21Oct02 GIL merge in writing of Velocities
21SEP23 GIL Fix python3 version of ephem calculations
21SEP15 GIL try PyEphem if pyephem is not available
21JUN28 GIL prepare to write spectra with velocities 
21JUN10 GIL fix writing different FFT sizes
21APR09 GIL add telescope altitude read/write
20DEC28 GIL fix parsing header separately from data
20DEC16 GIL file header
20NOV27 GIL separate the reading of the file header from the data
20NOV17 GIL use angles.str2deci() for parsing string angles
20NOV16 GIL fix reading Longitude outside of +/-90 degrees
20AUG26 GIL fix errors when trying to read a .not file
20APR16 GIL add recording of tSys, tRx, tRms
19NOV22 GIL reduce digits of spectral intensity
19NOV08 GIL add 3 more digits to Event MJD 
19SEP14 GIL only use gains[] to store SDR gains
19SEP11 GIL restore write_ascii_ave()
19JUN29 GIL diagnose errors in vel2chan
19JUN26 GIL fix error for smaller spectra introduced when adding events
19MAY10 GIL slight code cleanup
19MAR28 GIL clean up creation of time series versus channel series
19MAR25 GIL remove duplicate __init__
19FEB21 GIL copy data without interpreting
19JAN16 GIL add Event Reading and Writing
18DEC11 GIL add channel to freq or velocity functions
18MAY20 GIL code cleanup
18APR18 GIL add NAVE to save complete obsevering setup
18MAR10 GIL add labels for different integration types
18APR01 GIL add labels for different observing types
18MAR28 GIL merge in iplatlon with gnuradio companion upates
18MAR05 GIL add device parameter
18JAN25 GIL add all info included in the notes (.not) file
16JAN01 GIL initial version
"""

##################################################
# Imports
##################################################
import os.path
import datetime
import copy
import functools
import numpy as np
# angles is a local file.  Another package with this name can be installed too
try:
    from . import angles
except ImportError:
    # this file can also be used outside of the package
    import angles
    
# assume ephem can be loaded, then try
ephemOK = True
try:
    import ephem
except ImportError:
    print('Ephemerous Python Code needed!')
    print('In Linux type:')
    print('       sudo apt-get install python3-dev')
    print('       sudo apt-get install python3-pip')
    print('       sudo apt-get install python3-ephem')
    print('')
    ephemOK = False

MAXCHAN = 4096
OBSSURVEY = 0
OBSHOT = 1
OBSCOLD = 2
OBSREF = 3
NOBSTYPES = 4
obstypes = [OBSSURVEY, OBSHOT, OBSCOLD, OBSREF]
obslabels = ['SURVEY', 'HOT', 'COLD', 'REFERENCE']
# flags for recording state (either wait or record)
INTWAIT = 0
INTRECORD = 1
INTSAVE = 2
NINTTYPES = 3
intlabels = ['WAIT', 'RECORD', 'SAVE']
# Units for calibration
UNITCOUNTS = 0
UNITDB = 1
UNITKELVIN = 2
UNITBASELINE = 3  # kelvin units with baseline subtracted
UNITJANSKY = 3    # Baslne used to be Janskys; keep from braking old code
NUNITTYPES = 4
units = [UNITCOUNTS, UNITDB, UNITKELVIN, UNITBASELINE]
unitlabels = ['Counts', 'Power (dB)', 'Kelvin', 'Kelvin - Fit']
clight = 299792458. # speed of light in m/sec
#
TIMEPARTS = 2   # define time axis of an event; only I and Q 
#TIMEPARTS = 4  # defien time axis of an event; N Time I and Q

def utcToName( utc):
    """ 
    utcToName: returns the 'standard' ascii name of a file for utc date and time
    input:  utc - datetime value
    output: ascii string
    """
    strnow = utc.isoformat()
    # separate seconds from fraction of a second
    datestr = strnow.split('.')
    daypart = datestr[0]
    # remove 20 from 2019 dates
    yymmdd = daypart[2:19]
    yymmdd = yymmdd.replace(":", "")
    # end of utcToName() 
    return yymmdd

def degree2float(instring, hint):
    """
    degree2float() takes an input angle string in "dd:MM:ss.sss" format or dd.dd
    and returns a floating point value in degrees
    """
    outfloat = 0.0
    parts = instring.split(':')
    if len(parts) == 1:  # if only one part, then degrees
        outfloat = float(instring)
    elif len(parts) == 3:  # if three parts, then dd:mm:ss
        anangle = angles.DeltaAngle(instring)
        outfloat = anangle.d
    else:
        print("%s format error: %s, zero returned " % (hint, instring))
    return outfloat

def hour2float(instring, hint):
    """
    hour2float() takes an input hours string in "hh:MM:ss.sss" format or hh.hhh
    and returns a floating point value in degrees
    """
    outfloat = 0.0
    parts = instring.split(':')
    if len(parts) == 1:  # if only one part, then degrees
        outfloat = float(instring)
    elif len(parts) == 3:  # if three parts, then dd:mm:ss
        anangle = angles.AlphaAngle(instring)
        outfloat = anangle.d
    else:
        print("%s format error: %s, zero returned " % (hint, instring))
    return outfloat

def time2float(instring, hint):
    """
    time2float() takes an input time string in "hh:MM:ss.sss" or ss.sss format
    and returns a floating point time value in seconds
    """
    outfloat = 0.0
    parts = instring.split(':')
    if len(parts) == 1:  # if only one part, then degrees
        outfloat = float(instring)
    elif len(parts) == 3:  # if three parts, then dd:mm:ss
        atime = angles.AlphaAngle(instring)
        outfloat = atime.h*3600.
    else:
        print("%s format error: %s, zero returned " % (hint, instring))
    return outfloat


### average two utcs using the strange steps required by datetime
def aveutcs( utc1, utc2):
    """
    Ave Utcs takes as input two utc time and returns the average of these utcs
    Input and output 1st output are in datetime format.  The second output
    is the time interval between start and stop in seconds
    Glen Langston, 2018 April 20
    """

    # expecting utc1 before utc2, check and swap if necessary
    if utc1 > utc2:
        temp = utc1
        utc1 = utc2
        utc2 = temp

    dt = utc2 - utc1
    duration = dt.total_seconds()
    dt2 = dt/2
    # compute the average time of obs
    utcout  = utc1 + dt2
    return (utcout, duration)

# When a setting changes, the spectrum on its way still has older data, and so can the next one,
# because the receiver needs some time to change.  The averages leave out this many spectra
NSKIP = 2

def one_at_a_time(method):
    """
    Mark the methods of a block that must wait for each other with @one_at_a_time.
    A program can change a setting in its window while GNU Radio averages or saves a spectrum.
    The spectrum is finished first, so that a file never has the new settings with the old data.
    The block needs a self.lock = threading.RLock()
    """
    @functools.wraps(method)
    def wait_and_run(self, *args, **kwargs):
        with self.lock:
            return method(self, *args, **kwargs)
    return wait_and_run

def find_notes(noteName):
    """
    Return the name of a notes file, with .not at the end.  A new one starts as a copy of Watch.not
    """
    #always use .not extension for notes files
    noteName = os.path.splitext(str(noteName))[0] + '.not'
    if os.path.isfile(noteName):
        print('Setup File       : ', noteName)
    elif os.path.isfile("Watch.not"):
        try:
            import shutil
            shutil.copyfile("Watch.not", noteName)
            print("Created %s from file: Watch.not" % (noteName))
        except OSError:
            print("! Create the Note file %s, and try again !" % (noteName))
    return noteName

def make_folder(folder):
    """
    Make the folder for the saved files and return its name.  For a program in the home folder,
    ../data is outside of the home folder and can not be made.  Then use ./data
    """
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError as problem:
        print("! Can not make the folder %s: %s" % (folder, problem.strerror or problem))
        folder = "./" + os.path.basename(os.path.normpath(folder))
        os.makedirs(folder, exist_ok=True)
        print("! Files go to %s" % (os.path.abspath(folder)))
    return os.path.join(folder, "")    # with a / at the end

###
### iplatlon() is not a part of the class so that it is not required.
### These values may be manually entered into the notes file
###
def iplatlon():
    """
    iplatlon() uses the ip address to get the latitude and longitude
    The latitude and longitude are only rough, but usually 
    better han 100 km accuracy.  This is good enough for small antennas.
    """
    # default values for Green Bank, WV
    City = 'Green Bank'
    Region = 'West Virginia'
    Country = 'USA'
    lon = float( -79.8)
    lat = float( +38.4)
    try:
        import re
        import json
        from urllib.request import urlopen
    except:
        print('Can not find Python code for:')
        print('import re')
        print('import json')
        print('from urllib2 import urlopen')
        # returning Green bank
        return City, Region, Country, lat, lon

    try:
        data = str(urlopen('http://checkip.dyndns.com/').read())
    except:
        print('Can not open internet access to get Location')
        # returning Green bank
        return City, Region, Country, lat, lon

    try:
        IP = re.compile(r'(\d+.\d+.\d+.\d+)').search(data).group(1)
    except:
        print('Can not parse ip string')
        return City, Region, Country, lat, lon
    try:
        url = 'http://ipinfo.io/' + IP + '/json'
        response = urlopen(url)
        data = json.load(response)
    except:
        print('Can not get ip location from internet')
        return City, Region, Country, lat, lon

    org=data['org']
    City = data['city']
    Country=data['country']
    Region=data['region']

    loc = data['loc']
    locs = loc.split(',')
    lat = float( locs[0])
    lon = float( locs[1])

    print('\nYour IP details: ')
    print('IP       : {0} '.format(IP))
    print('Region   : {0}; Country : {1}'.format(Region, Country))
    print('City     : {0}'.format(City))
    print('Org      : {0}'.format(org))
    print('Latitude : ',lat,';  Longitude: ',lon)
    return City, Region, Country, lat, lon

def degree2float(instring, hint):
    """
    degree2float() takes an input angle string in "dd:MM:ss.sss" format or dd.dd
    and returns a floating point value in degrees
    """
    outfloat  = angles.str2deci( instring)
    return outfloat

def hour2float(instring, hint):
    """
    hour2float() takes an input hours string in "hh:MM:ss.sss" format or hh.hhh
    and returns a floating point value in degrees
    """
    outfloat = 0.0
    parts = instring.split(':')
    if len(parts) == 1:  # if only one part, then degrees
        outfloat = float(instring)
    elif len(parts) == 3:  # if three parts, then dd:mm:ss
        anangle = angles.AlphaAngle(instring)
        outfloat = anangle.d
    else:
        print("%s format error: %s, zero returned " % (hint, instring))
    return outfloat

def time2float(instring, hint):
    """
    time2float() takes an input time string in "hh:MM:ss.sss" or ss.sss format
    and returns a floating point time value in seconds
    """
    outfloat = 0.0
    parts = instring.split(':')
    if len(parts) == 1:  # if only one part, then degrees
        outfloat = float(instring)
    elif len(parts) == 3:  # if three parts, then dd:mm:ss
        atime = angles.AlphaAngle(instring)
        outfloat = atime.h*3600.
    else:
        print("%s format error: %s, zero returned " % (hint, instring))
    return outfloat

class Spectrum(object):
    """
    Define a Radio Spectrum/Event class for processing, reading and
    writing astronomical data.   Also used for Events
    """
    def __init__(self, nChan = MAXCHAN, nSamples = 0):
        """
        initialize all spectrum class values
        many will be overwritten laters
        By default; spectra are assumed.   
        To change to a time series set nSamples > 0, nChan = 0
        """
        noteA = ""
        noteB = ""
        gains = [0., 0., 0., 0., 0.] # gains are in dB
        utc = datetime.datetime.utcnow()
        telType = "Bubble Wrap Horn"
        observer = "Glen Langston"
        nChan = int(nChan)
        nSamples = int(nSamples)
        self.nChan = nChan
        self.nSamples = nSamples
        
        if self.nChan > self.nSamples:
            self.nSamples = 0
            self.nSpec = 1
            self.nTime = 0
            nData = max(self.nChan, 2)   # must have at least 2 channeles
            self.nChan = nData
            self.refChan = 0
            self.refSample = 0
        else:
            self.nChan = 0
            self.nSpec = 0
            self.nTime = 1
            self.refChan = 0
            nData = max( self.nSamples, 2) # must have at least 2 samples
            self.nSamples = nData
            self.refSample = self.nSamples/2
        xdata = np.zeros(nData)
        ydataA = np.zeros(nData)
        ydataB = np.zeros(nData)
        #now fill out the spectrum structure.
        self.writecount = 0
        self.count = int(0)          # count of spectra summed
        self.noteA = str(noteA).strip()      # observing note A
        self.noteB = str(noteB).strip()      # observing note B
        self.observer = str(observer)# name of the observer
        device = "airspy=0,pack=1,bias=1 " # AIRSPY with packed data and bias t 0n
        device = "rtl=0,bias=0 "     # rtl sdr dongle device string
        self.device = str(device)    # parameter string for SDR type
        datadir = "../data"
        self.datadir = str(datadir)  # directory for storing data
        site = "Moumau House"
        self.site = str(site)        # name of the observing site
        self.city = str("Green Bank") # observing city
        self.region = str("West Virginia") # observing region
        self.country = str("US")     # observing country
        self.gains = copy.deepcopy(gains)    # one or more gain parameters
        self.telaz = 0.              # telescope azimuth (degrees)
        self.telel = 0.    # telescope elevation (degrees)
        self.tellon = 0.   # geographic longitude negative = West (degrees)
        self.tellat = 0.   # geopgraphic latitude (degrees)
        self.telelev = 0.  # geographic elevation above sea-level (meteres)
        self.centerFreqHz = 1.0   # centerfrequency of the observation (Hz)
        self.bandwidthHz = 1.0   # sampleRate of the observation (Hz)
        self.refFreqHz = 1420405751.768 # (2) Hz
        self.deltaFreq = 1.0   # frequency interval between channels
        self.utc = utc   # average observation time (datetime class)
        self.lst = 0.    # local sideral time degrees, ie 12h = 180deg
        self.durationSec = 0.    # integrated observing time (seconds)
        self.seconds = 0.        # Seconds of day part of UTC time, for precision
        self.telType = str(telType) # "Horn, Parabola  Yagi, Sphere"
        # define size of horn or antenna (for parabola usuall A = B)
        self.telSizeAm = float(1.)  # A size parameter in meters
        self.telSizeBm = float(1.)  # B size parameter in meters
        self.etaA = .8 # antenna efficiency (range 0 to 1)
        self.etaB = .99 # efficiency main beam (range 0 to 1)
        self.bunit = 'Counts'       # brightness units
        self.tSys = 200.            # System Temperature (Kelvins)
        self.tRx = 100.             # Receiver Temperature (Kelvins)
        self.tRms = 2.              # Uncertainty in Sys measurement
        self.tint = 1.              # Average time for tRms+tSys measurement
        self.KperC = 100.           # Kelvins per Count
        self.gainFactor = 1.        # Gain Factor to normalize to other horns
        self.version = str("5.0.1") # merged python notebook version
        self.polA = str("X")        # polariation of A ydata: X, Y, R, L,
        self.polB = str("Y")        # polariation of B ydata: X, Y, R, L,
        self.polAngle = float(0.0)  # orientation of polariation of A
        self.frame = str("TOPO")    # reference frame (LSR, BARY, TOPO)
# compute coordinates from az,el location and date+time all angles in degrees
        self.ra = float(0.0)        # degrees, ie 12h => 180deg
        self.dec = float(0.0)
        self.gallon = float(0.0)
        self.gallat = float(0.0)
        self.az_sun = float(0.0)
        self.altsun = float(0.0)
        self.epoch = str("2000")
        self.fft_rate = 5000
        self.nave = 20              # setup parameters for NsfIntegrate
        self.nmedian = 4096         # setup parameters for NsfIntegrate
# finally the data
        self.xdata = xdata
        self.ydataA = ydataA
        self.ydataB = ydataB
# or the event; will reset nTime and nSamples to match event size
        self.epeak = 0.        # event peak
        self.erms = 0.         # event RMS
        self.emjd = 0.         # event Modified Julian Day
        return
    
    def __str__(self):
        """
        Define a spectrum summary string
        """
        secs = self.durationSec
        return "({0}, {1}, {2})".format(self.site, self.utc, str(secs))

    def radec2gal(self):
        """
        Compute the ra,dec (J2000) from Az,El location and time
        """
        rads = np.pi / 180.
        self.epoch = "2000"
        if ephemOK:
            
            radec2000 = ephem.Equatorial( \
                            rads*self.ra, rads*self.dec, epoch=ephem.J2000)
        # to convert to dec degrees need to replace on : with d
            gal = ephem.Galactic(radec2000)
            aparts = angles.phmsdms(str(gal.lon))
            self.gallon = angles.sexa2deci(aparts['sign'], *aparts['vals'])
            aparts = angles.phmsdms(str(gal.lat))
            self.gallat = angles.sexa2deci(aparts['sign'], *aparts['vals'])
        else:
            print("Can not compute Galactic Coordinates without Ephemerus")

    def datetime(self):
        """
        Return the date and time strings (in "standard format") from spectrum utc
        """
        autc = str(self.utc)             # get the ISO standard time format
        parts = autc.split(' ')
        date = parts[0]
        nd = len(date)
        date = date[2:nd]              # remove the "20" part of the year
        time = parts[1]
        time = time.replace('_', ':')  # put time back in normal hh:mm:ss format
        parts = time.split('.')        # trim off seconds part of time
        time = parts[0]
        return date, time

    def azel2radec(self):
        """
        Compute the ra,dec (J2000) from Az,El location and time
        """
        if ephemOK:
            location = ephem.Observer()
            location.lon = str(self.tellon) # at this point lon,lat are in degrees
            location.lat = str(self.tellat)
            location.elevation = self.telelev
        strnow = self.utc.isoformat()
        # convert Time string format into value for Observer
        dates = strnow.split('T')
        datestr = dates[0] + ' ' + dates[1]
        if ephemOK:
            location.date = datestr
        # compute Local Sidereal Time
            lst = location.sidereal_time()
            aparts = angles.phmsdms(str(lst))
            self.lst = angles.sexa2deci(aparts['sign'], *aparts['vals'], todeg=True)
#            print("lst: %s %s %7.3f" % (lst, datestr, self.lst))
#            self.lst = angles.sexa2deci(aparts['sign'], *aparts['vals'])
        ## Must set the date before calculating ra, dec!!!
        # radec_of() gives the position for the year 2000 already
            ra_a, dec_a = location.radec_of(str(self.telaz), str(self.telel))
            radec2000 = ephem.Equatorial(ra_a, dec_a, epoch=ephem.J2000)
        # Hours
            aparts = angles.phmsdms(str(radec2000.ra))
            self.ra = angles.sexa2deci(aparts['sign'], *aparts['vals'], todeg=True)
        # to convert to dec degrees need to replace on : with d
            aparts = angles.phmsdms(str(radec2000.dec))
            self.dec = angles.sexa2deci(aparts['sign'], *aparts['vals'])
        self.epoch = "2000"
        # now update galactic coordinates
        self.radec2gal()
        if ephemOK:
            sun = ephem.Sun(location)
            aparts = angles.phmsdms(str(sun.az))
            self.az_sun = angles.sexa2deci(aparts['sign'], *aparts['vals'])
            aparts = angles.phmsdms(str(sun.alt))
            self.altsun = angles.sexa2deci(aparts['sign'], *aparts['vals'])
        #end of azel2radec()
        return

##################################################
    def write_ascii_header(self, outfile, outname, doFreq = True, \
                         doHeader = True):
        """
        Write ascii header file containing astronomy data
        Inputs:  
        dirname    Directory where spectra/event will be written
        outname    Name of file to write
        doFreq     Flag writting frequency or velocity
        doHeader   Flag writting data header, or only intenisities
        """

    # need the current time to update coordiantes
        if self.writecount > 0:
            print("File %4d: %s (%d)" % (self.writecount, outname, self.count))
        outline = '# FILE      =  ' + outname + '\n'
        outfile.write(outline)
        self.noteA = self.noteA.replace('\n', '')
        self.noteA = self.noteA.strip()
        outline = '# NOTEA     = ' + self.noteA + '\n'
        outfile.write(outline)
        self.noteB = self.noteB.replace('\n', '')
        self.noteB = self.noteB.strip()
        outline = '# NOTEB     = ' + self.noteB + '\n'
        outfile.write(outline)
        self.observer = self.observer.replace('\n', '')
        self.observer = self.observer.strip()
        outline = '# OBSERVER  = ' + self.observer + '\n'
        outfile.write(outline)
        self.device = self.device.replace('\n', '')
        self.device = self.device.strip()
        outline = '# DEVICE    = ' + self.device + '\n'
        outfile.write(outline)
        self.datadir = self.datadir.replace('\n', '')
        self.datadir = self.datadir.strip()
        outline = '# DATADIR   = ' + self.datadir + '\n'
        outfile.write(outline)
        self.site = self.site.replace('\n', '')
        self.site = self.site.strip()
        outline = '# SITE      = ' + self.site + '\n'
        outfile.write(outline)
        self.city = self.city.replace('\n', '')
        self.city = self.city.strip()
        outline = '# CITY      = ' + self.city + '\n'
        outfile.write(outline)
        self.region = self.region.replace('\n', '')
        self.region = self.region.strip()
        outline = '# REGION    = ' + self.region + '\n'
        outfile.write(outline)
        self.country = self.country.replace('\n', '')
        self.country = self.country.strip()
        outline = '# COUNTRY   = ' + self.country + '\n'
        outfile.write(outline)
        self.telType = self.telType.replace('\n', '')
        self.telType = self.telType.strip()
        outline = '# TELTYPE   = ' + self.telType + '\n'
        outfile.write(outline)
        self.frame = self.frame.replace('\n', '')
        self.frame = self.frame.strip()
        outline = '# FRAME     = ' + self.frame + '\n'
        outfile.write(outline)
        ngains = len(self.gains)
        if ngains > 0:
            outline = '# GAIN1     = ' + str(self.gains[0]) + '\n'
            outfile.write(outline)
        if ngains > 1:
            outline = '# GAIN2     = ' + str(self.gains[1]) + '\n'
            outfile.write(outline)
        if ngains > 2:
            outline = '# GAIN3     = ' + str(self.gains[2]) + '\n'
            outfile.write(outline)
        if ngains > 3:
            outline = '# GAIN4     = ' + str(self.gains[3]) + '\n'
            outfile.write(outline)
        outline = '# Count     = ' + str(self.count) + '\n'
        outfile.write(outline)
        # match SETI/GUPPI KEYWORDS
        # https://www.cv.nrao.edu/~pdemores/GUPPI_Raw_Data_Format/
#        outline = '# CenterFreq= ' + str(self.centerFreqHz) + '\n'
        outline = '# REFFREQ   = ' + str(self.refFreqHz) + '\n'
        outfile.write(outline)
        outline = '# OBSFREQ   = ' + str(self.centerFreqHz) + '\n'
        outfile.write(outline)
#        outline = '# Bandwidth = '  + str(self.bandwidthHz) + '\n'
        outline = '# OBSBW     = '  + str(self.bandwidthHz) + '\n'
        outfile.write(outline)
        outline = '# Duration  = '  + str(self.durationSec) + '\n'
        outfile.write(outline)
        if self.nSpec > 0 and self.nChan > 0:
            self.deltaFreq = self.bandwidthHz/float(self.nChan)
        outline = '# DeltaX    = '  + str(self.deltaFreq) + '\n'
        outfile.write(outline)
        outline = '# TSYS      = '  + str(self.tSys) + '\n'
        outfile.write(outline)
        outline = '# TRX       = '  + str(self.tRx) + '\n'
        outfile.write(outline)
        outline = '# TRMS      = '  + str(self.tRms) + '\n'
        outfile.write(outline)
        outline = '# TINT      = '  + str(self.tint) + '\n'
        outfile.write(outline)
        outline = '# KPERC     = '  + str(self.KperC) + '\n'
        outfile.write(outline)
        outline = '# GAINFACT  = '  + str(self.gainFactor) + '\n'
        outfile.write(outline)
        outline = '# BUNIT     = '  + str(self.bunit).strip() + '\n'
        outfile.write(outline)
        outline = '# NCHAN     = '  + str(self.nChan) + '\n'
        outfile.write(outline)
        outline = '# NSPEC     = '  + str(self.nSpec) + '\n'
        outfile.write(outline)
        outline = '# NTIME     = '  + str(self.nTime) + '\n'
        outfile.write(outline)
        outline = '# NSAMPLES  = '  + str(self.nSamples) + '\n'
        outfile.write(outline)
        outline = '# EPEAK     = '  + str(self.epeak) + '\n'
        outfile.write(outline)
        outline = '# ERMS      = '  + str(self.erms) + '\n'
        outfile.write(outline)
        outline = '# EMJD      = %18.12f \n' % ( self.emjd)
        outfile.write(outline)
        outline = '# REFCHAN   = '  + str(self.refChan) + '\n'
        outfile.write(outline)
        outline = '# REFSAMPL  = '  + str(self.refSample) + '\n'
        outfile.write(outline)
        nave = self.nave
        outline = '# NAVE      = '  + str(nave) + '\n'
        outfile.write(outline)
        nmedian = self.nmedian
        outline = '# NMEDIAN   = '  + str(nmedian) + '\n'
        outfile.write(outline)
        outline = '# Fft_rate  = '  + str(self.fft_rate) + '\n'
        outfile.write(outline)
        strnow = self.utc.isoformat()
        dates = strnow.split('T')
        datestr = dates[0] + ' ' + dates[1]
        outline = '# UTC       = '  + datestr + '\n'
        outfile.write(outline)
        outline = '# SECONDS   = %18.10f \n' % (self.seconds)
        outfile.write(outline)
        lststr = angles.fmt_angle(self.lst/15., s1=":", s2=":", pre=3)  # convert to hours
        outline = '# LST       = '  + lststr[1:] + '\n'
        outfile.write(outline)
        outline = '# AZ        = '  + str(self.telaz) + '\n'
        outfile.write(outline)
        outline = '# EL        = '  + str(self.telel) + '\n'
        outfile.write(outline)
        anglestr = angles.fmt_angle(float(self.tellon), s1=":", s2=":")
        outline = '# TELLON    = '  + anglestr + '\n'
        outfile.write(outline)
        anglestr = angles.fmt_angle(float(self.tellat), s1=":", s2=":")
        outline = '# TELLAT    = '  + anglestr + '\n'
        outfile.write(outline)
        outline = '# TELALT    = '  + str(self.telelev) + '\n'
        outfile.write(outline)
        rastr = angles.fmt_angle(self.ra/15., s1=":", s2=":", pre=3) # convert to hours
        outline = '# RA        = '  + rastr[1:] + '\n'
        outfile.write(outline)
        decstr = angles.fmt_angle(self.dec, s1=":", s2=":")
        outline = '# DEC       = '  + decstr + '\n'
        outfile.write(outline)
        lonstr = angles.fmt_angle(self.gallon, s1=":", s2=":", pre=2)
        outline = '# GALLON    = '  + lonstr[1:] + '\n'
        outfile.write(outline)
        latstr = angles.fmt_angle(self.gallat, s1=":", s2=":", pre=2)
        outline = '# GALLAT    = '  + latstr + '\n'
        outfile.write(outline)
        altstr = angles.fmt_angle(self.altsun, s1=":", s2=":", pre=1)
        outline = '# ALT_SUN   = '  + altstr + '\n'
        outfile.write(outline)
        az_str = angles.fmt_angle(self.az_sun, s1=":", s2=":", pre=1)
        outline = '# AZ_SUN    = '  + az_str + '\n'
        outfile.write(outline)
        outline = '# ETAA      = '  + str(self.etaA) + '\n'
        outfile.write(outline)
        outline = '# ETAB      = '  + str(self.etaB) + '\n'
        outfile.write(outline)
        outline = '# POLANGLE  = '  + str(self.polAngle) + '\n'
        outfile.write(outline)
        outline = '# TELSIZEAM = '  + str(self.telSizeAm) + '\n'
        outfile.write(outline)
        outline = '# TELSIZEBM = '  + str(self.telSizeBm) + '\n'
        outfile.write(outline)
        outline = '# AST_VERS  = '  + str(self.version) + '\n'
        outfile.write(outline)

        # end of write_ascii_header()
        return

    def save_file(self, dirname, outname, replace = True):
        """
        Write a file while a program runs.  If that is not possible, for example because the disk
        is full, print the reason and go on.  Returns True if the file was written.
        With replace = False an earlier file stays, and this one gets a number, as in name_2.ast
        """
        name, extension = os.path.splitext(outname)
        n = 1
        while True:
            try:
                self.write_ascii_file(dirname, outname, mode='w' if replace else 'x')
                return True
            except FileExistsError:
                n = n + 1
                outname = "%s_%d%s" % (name, n, extension)
            except OSError as problem:
                print("! Can not write %s: %s" % (os.path.join(dirname, outname), problem.strerror or problem))
                return False

    def write_ascii_file(self, dirname, outname, doFreq = True, \
                         doHeader = True, doComputeX = False, mode = 'w'):
        """
        Write ascii file containing astronomy data
        Inputs:  
        dirname    Directory where spectra/event will be written
        outname    Name of file to write
        doFreq     Flag writting frequency or velocity
        doHeader   Flag writting data header, or only intenisities
        mode       'w' replaces an earlier file, 'x' does not
        """
        fullname = os.path.join(dirname, outname)
        outfile = open(fullname, mode)

        # if writing the observation summary header
        if doHeader:
            self.write_ascii_header( outfile, outname, doFreq=doFreq)
    
        if self.nTime > 0:            # if an event
            self.nSpec = 0            # then not a spectrum
            
        if doFreq:
            outline = "# N  Frequency  Intensity \n"
            outfile.write(outline)
            outline = "#       (Hz)    (%s) \n" % (self.bunit)
            outfile.write(outline)
        else:
            outline = "# N Velocity  Intensity \n"
            outfile.write(outline)
            outline = "#    (m/sec)  (%s) \n" % (self.bunit)
            outfile.write(outline)

        # if a spectrum in this data stream
        if self.nSpec > 0:
            leny = len(self.ydataA)
            leny = min(self.nChan, leny)
            
            dx = self.bandwidthHz/float(self.nChan)
            if self.refChan <= 1:
                print("Unusual Refchan: %d" % (self.refChan))
            x = self.centerFreqHz - (dx * self.refChan)
            if doComputeX: # if recomputing x values
                self.xdata = np.zeros(leny)

                # if not computing frequencies then computing velocities
                if not doFreq:
                    # else computing velocities                    
                    dx = - dx * clight / self.refFreqHz   # doppler shift definition
                    x = self.refFreqHz - x # high freq, going to us -> - Vel. 
                    x = x * clight / self.refFreqHz
                # now do the calculation
                for i in range(leny):
                    self.xdata[i] = x
                    x = x + dx
                # end of recomputing x 
            # if I/Q spectra
            if self.nSpec > 1:
                pformat = "%04d %s %.7g %.7g\n"
                for i in range(min(self.nChan, leny)):
                    outline = pformat % (i, str(int(x)), self.ydataA[i], self.ydataB[i])
                    outfile.write(outline)
                    x = x + dx
            else:
                pformat = "%04d %s %.7g\n"
                for i in range(min(self.nChan, leny)):
                    outline = pformat % (i, str(int(x)), self.ydataA[i])
                    outline = outline.replace('  ', ' ')
                    outfile.write(outline)
                    x = x + dx
            del outline
        # if this is an event
        if self.nTime > 0:
            dt = 1./self.bandwidthHz       # sample rate is inverse bandwidth
            t = -dt * self.refSample       # time tag relative to event sample
            leny = len(self.ydataA)
            self.nChan = 0                 # cannot be both samples and spectra
            if leny > self.nSamples:
                self.nSamples = leny
                print("Y array length and N Sample miss match:", leny, self.nSamples)
            if TIMEPARTS == 2:             # if not writing time
                outline = "#   I       Q\n"
                outfile.write(outline)
                pformat = "%.5f %.5f\n"
                if self.nSamples < 2:
                    print("Very small number of samples: ",self.nSamples)
                    print("N Chan: %5d; N  x: %5d " % (self.nChan, len(self.xdata)))
                    print("N y1  : %5d; N y2: %5d " % (len(self.ydataA), len(self.ydataB)))
                # avoid crash due to header mixup
                n = min( len(self.ydataA), self.nSamples)
                for i in range(n):
                    outline = pformat % (self.ydataA[i], self.ydataB[i])
                    outline = outline.replace(' 0.', ' .')
                    outline = outline.replace('-0.', '-.')
                    outfile.write(outline)
            else:                          # else writing sample #, time, I and Q
                outfile.write(outline)
                pformat = "%04d %11.9f %7.5f %7.5f\n"
                for i in range(self.nSamples):
                    outline = pformat % (i, t, self.ydataA[i], self.ydataB[i])
                    outline = outline.replace(' 0.', ' .')
                    outline = outline.replace('-0.', '-.')
                    outfile.write(outline)
                    t = t + dt
            del outline
        outfile.close()
        # end of write_ascii_file()

    def write_ascii_ast(self, dirname):
        """
        Write ascii file containing astronomy data
        File name is based on time of observation
        """
        outname = utcToName(self.utc)
        # distinguish events and hot load obs from regular observations
        if self.nSpec <= 0:               # if not a spectrum
            outname = outname + '.eve'    # must be an event
            self.nTime = 1
        else:                             # else a spectrum
            if self.telel > 0:
                outname = outname + '.ast'
            else:
                outname = outname + '.hot'
        self.write_ascii_file(dirname, outname)

    def write_ascii_ave(self, dirname):
        """
        Write ascii average file containing astronomy data
        File name is based on time of observation
        """
        yymmdd = utcToName( self.utc)
        yymmdd = yymmdd + "-ave"  # distiguish averages from observations
        # distinguish hot load and regular observations
        extension = '.ast'
        if self.bunit == 'Kelvins':
            extension = '.kel'
        elif self.telel < 0:
            extension = '.hot'
        else:
            extension = '.ast'
        outname = yymmdd + extension
        self.write_ascii_file(dirname, outname)

    def parse_spec_header(self, inlines):
        """ 
        Take input lines read and parse the header lines until reaching
        The data.
        """
        linecount = 0
        verbose = False
        #  scan the rows of the file stored in lines, and put the values into some variables:
        for line in inlines:
            parts = line.split()
            # exit when reaching end of the header
            if linecount == 0 and len(parts) > 1:
                parts[1] = parts[1].upper()
                if parts[1] not in ('FILE:', 'FILE'):
                    print("Warning: this may not be an NSF Spectrum file. First line: %s" % (line.strip()))
            linecount = linecount + 1
# if a very short or blank line
            if len(line) < 3:
                continue
            if linecount == 2:
                self.noteA = line[2:].replace('\n', '')
            if line[0] != "#":
                return linecount
            if line.strip() == "# END":
                return linecount
# if a comment or parameter line, decode value
            if line[0] == '#':
                if len(parts) < 2:         # only the "#"
                    continue
# parse keywords as upper case: ie Ra == RA
                parts[1] = parts[1].upper()
                if parts[1] == 'UTC':
                    timefmt = "%Y-%m-%d %H:%M:%S.%f"
                    if '.' not in parts[4]:    # exactly on a second
                        timefmt = "%Y-%m-%d %H:%M:%S"
                    utc = datetime.datetime.strptime(parts[3] + " " + parts[4], timefmt)
                    self.utc = utc
                if parts[1] == "SECONDS":
                    self.seconds = float(parts[3])
                if parts[1] == 'CENTERFREQ':
                    self.centerFreqHz = float(parts[3])
                # SETI/GUPPI Keywords
                if parts[1] == 'OBSFREQ':
                    self.centerFreqHz = float(parts[3])
                if parts[1] == 'REFFREQ':
                    self.refFreqHz = float(parts[3])
                # SETI/GUPPI Keywords
                if parts[1] == 'OBSBW':
                    self.bandwidthHz = float(parts[3])
                if parts[1] == 'CENTERFREQ=':
                    self.centerFreqHz = float(parts[2])
                if parts[1] == 'BANDWIDTH':
                    self.bandwidthHz = float(parts[3])
                if parts[1] == 'DURATION':
                    self.durationSec = float(parts[3])
                if parts[1] == 'DELTAX':
                    self.deltaFreq = float(parts[3])
                if parts[1] == 'LST':
                    # as of 20 Dec 2, the LST seems to be poorly set in raw data files
                    self.lst = angles.str2deci(parts[3], todeg=True)
#                    print("%s %7.3f" % (parts[3], self.lst))
#                    self.lst = x*15. # convert back to degrees
                    if verbose:
                        print(parts[3], self.lst)
                if parts[1] == 'AZ':
                    self.telaz = degree2float(parts[3], parts[1])
                if parts[1] == 'EL':
                    self.telel = degree2float(parts[3], parts[1])
                if parts[1] == 'COUNT':
                    self.count = int(parts[3])
                if parts[1] == 'NCHAN':
                    self.nChan = int(parts[3])
                    if self.nChan > self.nSamples:
                        nData = max( self.nChan, self.nSamples)
                        self.xdata = np.zeros(nData)
                        self.ydataA = np.zeros(nData)
                        self.ydataB = np.zeros(nData)
                if parts[1] == 'NSAMPLES':
                    self.nSamples = int(parts[3])
                    if self.nChan < self.nSamples:
                        nData = max( self.nChan, self.nSamples)
                        self.xdata = np.zeros(nData)
                        self.ydataA = np.zeros(nData)
                        self.ydataB = np.zeros(nData)
                if parts[1] == 'BUNIT':
                    otherparts = line.split('=')
                    self.bunit = str(otherparts[1]).strip()
                    if verbose:
                        print('Bunit    ', self.bunit)
                if parts[1] == 'NSPEC':
                    self.nSpec = int(parts[3])
                if parts[1] == 'NTIME':
                    self.nTime = int(parts[3])
                    if self.nTime > 0:
                        self.nSpec = 0
                if parts[1] == 'NAVE':
                    self.nave = int(parts[3])
                if parts[1] == 'NMEDIAN':
                    self.nmedian = int(parts[3])
                if parts[1] == 'REFCHAN':
                    self.refChan = float(parts[3])
                if parts[1] == 'REFSAMPL':
                    self.refSample = float(parts[3])
                if parts[1] == 'FFT_RATE':
                    self.fft_rate = int(parts[3])
                    if self.fft_rate < 1:
                        self.fft_rate = 1
                if parts[1] == 'ETAA':
                    self.etaA = float(parts[3])
                if parts[1] == 'ETAB':
                    self.etaB = float(parts[3])
                if parts[1] == 'POLANGLE':
                    self.polAngle = float(parts[3])
                if parts[1] == 'EPEAK':
                    self.epeak = float(parts[3])
                if parts[1] == 'ERMS':
                    self.erms = float(parts[3])
                if parts[1] == 'EMJD':
                    self.emjd = float(parts[3])
                for key, name in (('TSYS', 'tSys'), ('TRX', 'tRx'), ('TRMS', 'tRms'), ('TINT', 'tint'),
                                  ('KPERC', 'KperC'), ('GAINFACT', 'gainFactor'),
                                  ('TELSIZEAM', 'telSizeAm'), ('TELSIZEBM', 'telSizeBm')):
                    if parts[1] == key:
                        setattr(self, name, float(parts[3]))
                # parse  GAIN1 = 10. etc; but ignore GAINS = line
                apart = parts[1]
                ifind = apart.find("GAIN")
                if ifind >= 0:
                    if verbose:
                        print(parts)
                    gainnumber = str(apart[ifind+4])
                    if gainnumber.isdigit():
                        i = int(gainnumber)
                        n = len(parts)
                        self.gains[i-1] = float(parts[n-1])
                        if verbose:
                            print('Gain %d: %f' % (i, self.gains[i-1]))
                if parts[1] == 'OBSERVER':
                    otherparts = line.split('=')
                    self.observer = str(otherparts[1]).strip()
                    if verbose:
                        print('Observer: ', self.observer)
                if parts[1] == 'DEVICE':
                    otherparts = line.split('=', 1)
                    if len(otherparts) > 1:
                        self.device = str(otherparts[1]).strip()
                    else:
                        print('Error parsing device : ', line)
                    if verbose:
                        print('Device  : ', self.device)
                if parts[1] == 'DATADIR':
                    otherparts = line.split('=', 1)
                    if len(otherparts) > 1:
                        self.datadir = str(otherparts[1]).strip()
                    else:
                        print('Error parsing datadir : ', line)
                    if verbose:
                        print('DataDir : ', self.datadir)
                if parts[1] == 'SITE':
                    otherparts = line.split('=')
                    self.site = str(otherparts[1]).strip()
                    self.noteA = self.site # site is new note in interface
                    if verbose:
                        print('Site    : ', self.site)
                if parts[1] == 'CITY':
                    otherparts = line.split('=')
                    self.city = str(otherparts[1]).strip()
                    if verbose:
                        print('City    : ', self.city)
                if parts[1] == 'REGION':
                    otherparts = line.split('=')
                    self.region = str(otherparts[1]).strip()
                    if verbose:
                        print('Region  : ', self.region)
                if parts[1] == 'COUNTRY':
                    otherparts = line.split('=')
                    self.country = str(otherparts[1]).strip()
                    if verbose:
                        print('Country : ', self.country)
                if parts[1] == 'NOTEA':
                    otherparts = line.split('=')
                    self.noteA = str(otherparts[1]).strip()
                    if verbose:
                        print('Note A  : ', self.noteA)
                if parts[1] == 'NOTEB':
                    otherparts = line.split('=')
                    self.noteB = str(otherparts[1]).strip()
                    if verbose:
                        print('Note B  : ', self.noteB)
                if parts[1] == 'AST_VERS':
                    otherparts = line.split('=')
                    if verbose:
                        self.version = str(otherparts[1]).strip()
                if parts[1] == 'FRAME':
                    otherparts = line.split('=')
                    self.frame = str(otherparts[1]).strip()
                    if verbose:
                        print('FRAME  : ', self.frame)
                if parts[1] == 'TELTYPE':
                    otherparts = line.split('=')
                    self.telType = str(otherparts[1]).strip()
                    if verbose:
                        print('Tel Type: ', self.telType)
                if parts[1] == 'LON' or parts[1] == 'GALLON':
                    aparts = angles.phmsdms(parts[3])
                    x = angles.sexa2deci(aparts['sign'], *aparts['vals'])
                    self.gallon = x
                if parts[1] == 'LAT' or parts[1] == 'GALLAT':
                    aparts = angles.phmsdms(parts[3])
                    x = angles.sexa2deci(aparts['sign'], *aparts['vals'])
                    self.gallat = x
# if parse telescope geographic latitude and longitude into float
                if parts[1] == 'TELLON':
                    self.tellon = angles.str2deci( parts[3])
                    if verbose:
                        print("TELLON: %s %7.3f" % (parts[3], self.tellon))
                if parts[1] == 'TELLAT':
                    self.tellat = angles.str2deci( parts[3]) 
                    if verbose:
                        print("TELLAT: %s %7.3f" % (parts[3], self.tellat))
                if parts[1] == 'TELALT':
                    self.telelev = float( parts[3]) 
                    if verbose:
                        print("TELALT: %s %7.3f" % (parts[3], self.telelev))
# parse ra, dec into float
                if parts[1] == 'RA':
                    aparts = angles.phmsdms(parts[3])
                    x = angles.sexa2deci(aparts['sign'], *aparts['vals'])
                    self.ra = x * 15. # convert back to degrees
                    if verbose:
                        print('RA', parts[3], aparts, x)
                if parts[1] == 'DEC':
                    aparts = angles.phmsdms(parts[3])
                    x = angles.sexa2deci(aparts['sign'], *aparts['vals'])
                    self.dec = x
# if sun coordinates into a float
                if parts[1] == 'ALT_SUN':
                    aparts = angles.phmsdms(parts[3])
                    x = angles.sexa2deci(aparts['sign'], *aparts['vals'])
                    self.altsun = x
                if parts[1] == 'AZ_SUN':
                    aparts = angles.phmsdms(parts[3])
                    x = angles.sexa2deci(aparts['sign'], *aparts['vals'])
                    self.az_sun = x
# this is the end of the if first character is a # IF statement

# sometimes there are user comments in the top few lines; ignore
            if linecount < 5:
                continue
        # should not return from here, as end of header is detected above
        return linecount
    
    def read_spec_ast(self, fullname, doDebug=False):
        """
        Read an ascii radio Spectrum file or an event in radio samples and
        fill a Spectrum object
        """
        # turn on/off printing
        verbose = True
        verbose = False
        # Read the file.
        try:
            if os.path.isfile(fullname):
                f2 = open(fullname, 'r', encoding='utf-8', errors='replace')
            else:
                print("Not a valid file name: %s" % (fullname))
                self.nChan = 0
                self.nSamples = 0
                return
        except:
            print("Can Not open File: %s" % (fullname))
            self.nChan = 0
            self.nSamples = 0
            return
        
# read the whole file into a single variable, which is a list of every row of the file.
        inlines = f2.readlines()
        f2.close()

# initialize some variable to be lists:
        x1 = []
        y1 = []
        y2 = []

        linecount = self.parse_spec_header( inlines)
        datastart = linecount - 1
        datacount = 0
        if doDebug:
            print ("%3d Header lines; First data line: %s" % \
                   ( linecount,inlines[datastart]))
        # all remaining are data
        inlines = inlines[datastart:]
        # for all remaining lines in file
        for line in inlines:
# start data processing
            datacount = datacount+1
            p = line.split(" ")
            nparts = len(p)
            if nparts < 2:
                continue
            if self.nSpec > 0:  # if there are spectra in the file
                try:
                    x1.append(float(p[1]))
                except:
                    x1.append(0.0)
                try:
                    y1.append(float(p[2]))
                except:
                    y1.append(0.0)
                if self.nSpec > 1:
                    try:
                        y2.append(float(p[3]))
                    except:
                        y2.append(0.0)

            #else this file contains an event; a time series of samples
            if self.nTime > 0:
                if nparts == 2:
                    # event time format: I, Q
                    # p[0] is index, which is skipped in processing
                    try:
                        y1.append(float(p[0]))
                    except:
                        y1.append(0.0)
                    try:
                        y2.append(float(p[1]))
                    except:
                        y2.append(0.0)
                else:
                    # event time format: index, dt, I, Q
                    # p[0] is index, which is skipped in processing
                    try:
                        x1.append(float(p[1]))
                    except:
                        x1.append(0.0)
                    try:
                        y1.append(float(p[2]))
                    except:
                        y1.append(0.0)
                    try:
                        y2.append(float(p[3]))
                    except:
                        y2.append(0.0)

        # at this point all data and header keywords are read
        y1 = np.array(y1)           # always transfer values series
        nData = len(y1)
        self.ydataA[0:nData] = y1           # always transfer values series
        if self.nSpec > 0:
            if nData != self.nChan:
                print( "Warning: channel expected not read count: %d != %d" \
                       % (self.nChan, nData))
                print("For file: %s" % (fullname))
            x1 = np.array(x1)
            self.xdata[0:nData] = x1       # transfer x axis; channels or time
            if self.nSpec > 1:             # if more than one spectrum
                y2 = np.array(y2)
                self.ydataB[0:nData] = y2   # transfer it too
            self.nChan = nData
            self.nSamples = 0
        if self.nTime > 0:
            self.nSamples = nData
            self.nChan = 0
            self.ydataB = np.array(y2)       # transfer Q samples
            dt = 1./(self.bandwidthHz)     # compute time per sample
            t = -dt * self.refSample     # time tag relative to reference sample
            if verbose:
                print("Time Offset of First Sample (%d): %15.9f (s)" % ( self.refSample, t))
            self.xdata = np.zeros(self.nSamples)
            for iii in range( self.nSamples):
                self.xdata[iii] = t
                t += dt

        if self.refChan <= 1.:
            self.refChan = self.nChan/2
        return #end of read_spec_ascii

    def foldfrequency(self):
        """
        foldfrequency flips and averages the folded xaxis
        This function was only used while there was a problem with data taking
        """
        yfold = self.ydataA[::-1]
#        print len(yfold)
        yfold = self.ydataA + yfold
#        yfold = yfold * 0.5
        yfold = yfold
        return yfold

    def chan2freq( self, chan):
        """
        Compute channel based on input frequencies (should work with np arrays)
        chan: channel (or channels to compute frequencies) integers or floats
        """
        
        ndata = len(self.xdata)
        dx = self.bandwidthHz/float(ndata)
        chan = np.array( chan)
        dchan = chan - self.refChan
        dx = dx * dchan
        freq = self.centerFreqHz + dx
        
        return freq  # output frequency in Hz
    #end of chan2freq

    def chan2vel( self, chan, nureference):
        """
        Compute velocity (km/sec) based on input channel
        """
        
        chan = np.array( chan)
        freq = self.chan2freq( chan)
        dfreq = nureference - freq
        vel = clight * dfreq / (1000. * nureference) # convert to km/sec
        
        return vel
    #end of chan2vel

    def freq2chan( self, freq):
        """
        Compute channel for an input frequency (Hz)
        should work for an array of frequencies
        """
        ndata = len(self.xdata)
        dx = self.bandwidthHz/float(ndata)

        # convert to an array of floats
        freq = np.array( freq)
        # compute frequency offset from reference
        dfreq = freq - self.centerFreqHz
        # comppute number of channels from middle
        dchan = dfreq/dx
        # must include reference channel in offset 
        chan = dchan + self.refChan
#        print "freq2chan: dx, ndata: ", dx, ndata
#        print "freq2chan: nChan, refChan: ", self.nChan, self.refChan
#        print "freq2chan: freq, dfreq, chan, dchan:", freq, dfreq, chan, dchan
        return chan
    #end of freq2chan

    def vel2chan( self, vel, nureference):
        """
        Compute channels for an input (array of velocities in km/sec
        """
        
        velms = np.array( vel) * 1000.  # convert to m/sec
        # compute doppler shift adujustment of frequency
        dfreq = velms * nureference / clight
        # negative velocity corresponds to higher frequency
        freq = nureference - dfreq 
        # now convert new frequency to channel
        chan = self.freq2chan( freq)
#        print 'vel2chan freq: ',freq, chan
        return chan
    #end of vel2chan

    def vel2freq( self, vel, nureference):
        """
        Compute frequencies (Hz) for an input array of velocities (km/sec)
        """
        
        ndata = len(self.xdata)
        dx = self.bandwidthHz/float(ndata)
        vel = np.array( vel)
        freq = (vel * 1000. * nureference / clight) 
        freq = nureference - freq

        return freq
    #end of vel2freq

    def freq2vel( self, freq, nureference):
        """
        Compute velocity (km/sec) for an input frequency (Hz)
        should work for an array of frequencies
        """

        chan = self.freq2chan( freq)
        vel = self.chan2vel( chan, nureference)   # already in km/sec
        return vel
    #end of freq2vel

    def velocities( self, nureference):
        """
        velocities takes as input a spectrum and a reference frequency
        and returns a list/array of velocities in km/sec
        """
        freq = self.xdata
#        print 'Velocities: freq: ', freq[300], freq[700]
        vel = self.freq2vel( freq, nureference)  # convert to km/sec
        return vel
# end of velocities()

def lines(linelist, lineWidth, x, y):
    """
    lines takes a list of lines to interpoate, interpolates over the RFI
    linelistHz list of line frequencies
    lineWidth = width of lines to interpolate (channels)
    x = frequencies in the same units as linelist
    y = intensities
    """

    nline = len(linelist) 
    nwidths = len(lineWidth)  # use last value if more lines than widths

    nx = len(x)
    nx2 = int(nx/2)
    ny = len(y)
    if nx != ny:
        print("x and y data do not match", nx, ny)
        return y

    yout = copy.deepcopy(y) # init the output
    
    increasing = x[nx2+1] > x[nx2]

    for jjj in range(nline): # for all iines
        
        # find line position
        nu = linelist[jjj]
        nwidth = lineWidth[min(jjj, nwidths-1)]
        nwidth2 = max(1, nwidth//2)
        iline = 0

        for iii in range(nwidth2, nx-nwidth2-1): # stay inside the data
            if increasing: # if x increasing with channel
                if x[iii] <= nu and nu < x[iii+1]:
                    iline = iii+1
                    break
            else:  # else x decreasing with chanel
                if x[iii] >= nu and nu > x[iii+1]:
                    iline = iii+1
                    break

        if iline == 0:       # if line not in data
            continue

#        print 'Line %d: %f, %d; %f,%f' % (jjj, nu, nwidth2, x[iline-nwidth2],y[iline-nwidth2])
#        print 'Line %d: %f, %d; %f,%f' % (jjj, nu, nwidth2, x[iline],y[iline])
#        print 'Line %d: %f, %d; %f,%f' % (jjj, nu, nwidth2, x[iline+nwidth2],y[iline+nwidth2])

# if here found the line
        ya = y[iline-nwidth2]
        yb = y[iline+nwidth2]
        for iii in range(0, nwidth):
            kkk = iii+iline-nwidth2
            yout[kkk] = ((ya * (nwidth-iii)) + (yb * iii))/float(nwidth)
#            print 'Line %d: %f,%f' % (kkk, y[kkk], yout[kkk])
 
    return yout

# HISTORY
# 18Apr12 GIL move the line interpolation function into radioastronomy
# 18Feb12 GIL restore fold function for ubuntu WX generated data
# 16AUG17 GIL separate out modules and ephemeris
# 15JUN04 GIL recording working, but having trouble with display
# 15JUN02 GIL return coordinates so that the data can be understood
# 15MAY29 GIL get averaging functioning and also periodic updates
# 15MAY16 GIL start creating averages
# 15MAY15 GIL try to reduce the cpu load
# 15MAY05 GIL have recording working now.  still too much CPU usage.
# 15MAY04 GIL found that the program was taking too much CPU
#             performance was fine once sleep of 10ms was added
# 15MAY01 GIL Initial version


# File: 18-02-10T201333.ast
# NOTEA     = ubuntu linux new bubble horn with lid
# NOTEB     = Test of code
# OBSERVER  = Glen Langston
# SITE      = Moumau House
# CITY      = Green Bank
# REGION    = West Virginia
# COUNTRY   = US
# TELTYPE   = Pyramid Horn
# FRAME     = TOPO
# GAINS     = 14.0; 11.0; 11.0
# GAIN1     = 14.0
# GAIN2     = 11.0
# GAIN3     = 11.0
# Count     = 32027
# CenterFreq= 1419000000.0
# Bandwidth = 6000000.0
# Duration  = 37.422869
# DeltaX    = 5859.375
# NCHAN     = 1024
# NSPEC     = 1
# Fft_rate  = 5000
# UTC       = 2018-02-10 20:13:33.334787
# LST       = 00:17:36.520
# AZ        = 180.0
# EL        = 70.0
# TELLON    = -79:50:22.920
# TELLAT    = +38:25:59.160
# RA        = 00:15:45.450
# DEC       = +18:13:40.700
# GALLON    = 111:09:09.80
# GALLAT    = -43:49:34.30
# ALT_SUN   = +25:29:02.8
# AZ_SUN    = +223:38:57.2
# ETAA      = 0.8
# ETAB      = 0.99
# POLANGLE  = 0.0
# TELSIZEAM = 1.0
# TELSIZEBM = 1.0
# AST_VERS  = 03.01
###0000 1416002929 3.47444e-09
###0001 1416008789 1.66126e-09
###0002 1416014648 3.1796e-10
