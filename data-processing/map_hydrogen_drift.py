import sys
import ephem
import numpy as np
import time
import argparse
import glob
import re
import h5py

# =====================================================================
# Set the radio here or pass --sdr on the command line. The choice sets
# the frequency windows for the hydrogen-line integral and the baseline fit.
#
# The radios record very different bandwidths. An Airspy at 10 MHz covers
# about +-700 km/s around the line. An RTL-SDR at 2.4 MHz covers about
# +-230 km/s, so a window outside its band contains no data.
#
SDR = "airspy"      # run with --help to see the full list
#
# =====================================================================

# Windows per radio, in Hz. Velocities are relative to the 1420.40575 MHz
# rest frequency; positive means receding (redshifted, lower frequency).
#
#   band     - band recorded by that setup, used by the band check below
#   hi       - range for the hydrogen-line integral
#   baseline - ranges for the continuum fit. They must be free of Galactic
#              hydrogen, so they sit far out in the band.
#
# Each entry matches the setup on
#   rail.wvu.edu/dspira/Spectrometer_sourceblock_settings
# The old per-radio flowgraphs in the archived dspira repository used other
# tunings and do not match these windows. If freq or samp_rate differ from
# the documented values, the band check below reports that the windows do
# not fit the file.
#
SDR_WINDOWS = {
    # Airspy R2 and LimeSDR: flowgraph defaults, freq 1419 MHz and samp_rate
    # 10e6, so 1414-1424 MHz. The whole line fits with a baseline on each
    # side. The Lime uses its own source block with the same freq and
    # samp_rate, so the band is identical.
    "airspy": {
        "band": (1414.0e6, 1424.0e6),
        "hi": (1419.0e6, 1421.8e6),                      # +297 to -295 km/s
        "baseline": [(1415.0e6, 1418.0e6),               # +1141 to +508 km/s
                     (1422.5e6, 1423.5e6)],              #  -442 to  -653 km/s
    },
    "lime": {
        "band": (1414.0e6, 1424.0e6),
        "hi": (1419.0e6, 1421.8e6),
        "baseline": [(1415.0e6, 1418.0e6), (1422.5e6, 1423.5e6)],
    },
    # Airspy Mini: samp_rate 6e6, freq 1419 MHz -> 1416-1422 MHz.
    # The line fits but 1422.5-1423.5 MHz does not, so the baseline is on the
    # red side only.
    "airspy-mini": {
        "band": (1416.0e6, 1422.0e6),
        "hi": (1419.0e6, 1421.6e6),                      # +297 to -253 km/s
        "baseline": [(1416.3e6, 1418.0e6)],              # +866 to +508 km/s
    },
    # PlutoSDR: samp_rate 3.5e6 and freq 1421e6 -> 1419.25-1422.75 MHz.
    # The lesson sets both. At the default 1419 MHz a 3.5 MHz band stops at
    # 1420.75 MHz, leaving little room on the blue side.
    # The red side has no room for a baseline (1419.25-1419.5 is band edge),
    # so the continuum is fitted on the blue side and extrapolated across
    # the line.
    "pluto": {
        "band": (1419.25e6, 1422.75e6),
        "hi": (1419.5e6, 1421.8e6),                      # +191 to -295 km/s
        "baseline": [(1421.95e6, 1422.55e6)],            # -326 to -452 km/s
    },
    # RTL-SDR: samp_rate 2.4e6 and freq 1420.5e6 -> 1419.3-1421.7 MHz.
    #
    # Both settings are required; the lesson page gave only samp_rate until
    # August 2026. At the default freq of 1419 MHz a 2.4 MHz band runs
    # 1417.8-1420.2 MHz, and the 1420.4058 MHz line is 0.2 MHz outside it,
    # so the file contains no hydrogen. If an RTL-SDR file maps to nothing,
    # check its freq_start.
    #
    # The band is only +-230 km/s even when tuned correctly:
    #  - the line is clipped at both ends;
    #  - no part of the band is guaranteed free of Galactic hydrogen, so the
    #    baseline strips below are the best available. Faint high-velocity
    #    emission can be subtracted with the continuum;
    #  - the radio is tuned 0.1 MHz above the line, so its band-centre
    #    spurious tone lands at -20 km/s, on the hydrogen. The script masks
    #    it (see dc_freq below). Retuning the flowgraph by about 1 MHz would
    #    avoid it.
    # RTL-SDR maps show where the Milky Way is. Treat the numbers as
    # indicative.
    "rtlsdr": {
        "band": (1419.3e6, 1421.7e6),
        "hi": (1419.6e6, 1421.4e6),                      # +170 to -210 km/s
        "baseline": [(1419.40e6, 1419.55e6),             # +212 to +180 km/s
                     (1421.45e6, 1421.60e6)],            #  -220 to  -252 km/s
    },
}

# Rest frequency of the 21 cm line. Velocities are measured from here.
H1_REST_HZ = 1420.40575177e6
C_KMS = 299792.458

# Half-width in Hz of the strip blanked at the band centre.
#
# These radios have a spurious tone at the band centre from LO leakage in a
# zero-IF receiver. It follows the tuning frequency, so the script computes
# its position from each file.
#
# The width comes from the original script, which blanked a fixed
# 1419.98-1420.1 MHz (120 kHz). The tone itself is about one FFT bin, 586 Hz
# on an RTL-SDR at 2.4 MHz with vec_length 4096, so 120 kHz is about two
# hundred times wider than needed.
#
# On radios with wide bands this has no effect. On an RTL-SDR the blanked
# strip lands next to the line. A synthetic 20 K line, analytic integral
# 1587.2 K km/s, gives:
#
#     tuning        band recorded        reported     error
#     1420.4 MHz    1419.2-1421.6 MHz     1093.7      -31%   (line at centre)
#     1420.5 MHz    1419.3-1421.7 MHz     1177.6      -26%   (lesson setting)
#     1420.8 MHz    1419.6-1422.0 MHz     1568.6      -1.2%
#
# RTL-SDR maps therefore read about a quarter low. Retuning the flowgraph to
# 1420.8 MHz or narrowing this constant (a few kHz would be enough) would fix
# it. Neither has been checked against a real observation, and changing the
# constant changes every RTL-SDR result, so the default stays at 60 kHz.
DC_MASK_HALFWIDTH_HZ = 6.0e4


POINTING_HELP = (
    "The 'pointing' box in the hdf5_sink block records where the telescope was\n"
    "aimed. Write it as azimuth then elevation in degrees, for example:\n"
    "    A180E40      (azimuth 180, elevation 40)\n"
    "    180,40       also accepted\n"
    "The block ships with the placeholder 'AZ,EL' in that box. Replace it before\n"
    "you observe. A file saved with the placeholder cannot be mapped."
)

_NUM = r"(-?\d+(?:\.\d+)?)"
_SEP = r"[\s,;/°]*"
# Azimuth first: A / Az / azimuth, then E / El / elevation. The lookbehind
# keeps the 'a' at the end of words such as "Data", "Path" and "Antenna"
# from being read as an azimuth marker ("Data 5 A180E40" must not give 5, 40).
_AZ_EL = re.compile(
    r"(?<![A-Za-z])A(?:Z(?:IMUTH)?)?\s*[:=]?\s*" + _NUM + _SEP +
    r"E(?:L(?:EVATION)?)?\s*[:=]?\s*" + _NUM, re.I)
# Elevation first: EL / ALT spellings, then AZ.
_EL_AZ = re.compile(
    r"(?<![A-Za-z])(?:EL(?:EVATION)?|ALT(?:ITUDE)?)\s*[:=]?\s*" + _NUM + _SEP +
    r"A(?:Z(?:IMUTH)?)?\s*[:=]?\s*" + _NUM, re.I)


def parse_pointing(pointing):
    """Read an azimuth and elevation in degrees from the sink's pointing string.

    Returns (azimuth, elevation) in degrees, or None if the string is
    ambiguous. A skipped file is reported; a sample placed at the wrong spot
    on the map would go unnoticed.

    Accepted: 'A180E40', 'A180E40.', 'Az180 El40', 'AZ 180 EL 40',
    'azimuth=180, elevation=40', 'El40 Az180', 'ALT 40 AZ 180', and a bare
    '180,40' (read as azimuth, elevation). A label before the pointing is
    allowed if it has no digits that could be confused with it.

    Rejected: the block's 'AZ,EL' placeholder; strings with no numbers;
    strings with extra numbers and no AZ/EL markers ('scan 3: 180,40' could
    be azimuth 3 or 180); and any azimuth outside 0..360 or elevation outside
    -90..90.
    """
    if pointing is None:
        return None
    s = str(pointing).strip()

    m = _AZ_EL.search(s)
    if m:
        az, el = float(m.group(1)), float(m.group(2))
    else:
        m = _EL_AZ.search(s)
        if m:
            el, az = float(m.group(1)), float(m.group(2))
        else:
            nums = re.findall(r"-?\d+(?:\.\d+)?", s)
            # Use bare numbers only when there are exactly two. With a third
            # number there is no way to know which two are the pointing.
            if len(nums) != 2:
                return None
            az, el = float(nums[0]), float(nums[1])

    if not (0.0 <= az <= 360.0) or not (-90.0 <= el <= 90.0):
        return None
    return az, el


def distance(phi1,lam1,phi2,lam2):
    '''based on vincenty formula   phi is latitude, lam is longitude'''
    num = np.sqrt((np.cos(phi2)*np.sin(np.abs(lam1-lam2)))**2 + (np.cos(phi1)*np.sin(phi2) - np.sin(phi1)*np.cos(phi2)*np.cos(np.abs(lam1-lam2)))**2)
    denom = ( np.sin(phi1)*np.sin(phi2) + np.cos(phi1)*np.cos(phi2)*np.cos(np.abs(lam1-lam2)))
    dist = np.arctan2(num,denom)
    return dist

def telescope(lat = "38.433", lon = "-79.8397" ):
    ## gbo
    tel = ephem.Observer()
    tel.long = lon                
    tel.lat = lat
    tel.pressure = 0
    tel.temp = 0                         
    return tel

seconds_per_julian_day = 86400
d = ephem.Date('1970/01/01 00:00:00:00')

def azEl2Gal(Az, El, t, tel):
    djd = d + t/seconds_per_julian_day
    tel.date=djd
    ra, dec = tel.radec_of(Az,El)
    eq = ephem.Equatorial(ra,dec)
    gc = ephem.Galactic(eq)
    return gc.long, gc.lat

tel = telescope()

if __name__ == '__main__':

    parser = argparse.ArgumentParser(description="Create map from h5 files in a directory") # description is the first line of the docstring
    parser.add_argument('-d', '--directory', action='store', type=str, default=".", help="directory where hdf5 data files are stored")
    parser.add_argument('-n', '--longitude', action='store', type=str, default="-79.8397", help="longitude on earth, in degrees. Negative if west.  Defaults to Green Bank.")
    parser.add_argument('-l', '--latitude', action='store', type=str, default="38.433", help="latitude on earth, in degrees.  Defaults to Green Bank.")
    parser.add_argument('-g', '--gain', action='store', type=str, default=None, help="csv File with gain solution")
    parser.add_argument('-t', '--tsys', action='store', type=str, default=None, help="csv file with temperature solution")
    parser.add_argument('-s', '--sdr', action='store', type=str, default=SDR,
                        choices=sorted(SDR_WINDOWS),
                        help="radio that recorded the data; sets the frequency "
                             "windows. Defaults to the SDR setting near the top of "
                             "this file (currently %r)." % SDR)
    args = parser.parse_args()

    win = SDR_WINDOWS[args.sdr]
    print("using windows for: %s" % args.sdr)
    print("  hydrogen integrated over %.3f - %.3f MHz"
          % (win['hi'][0]/1e6, win['hi'][1]/1e6))

    fstring = args.directory + "/*.h5"
    fs = glob.glob(fstring)

    if args.gain:
        gain = np.loadtxt(args.gain, delimiter=',')
    else:
        gain = 1.0
    
    if args.tsys:
        tsys = np.loadtxt(args.tsys, delimiter=',')
    else:
        tsys = 0.0

    tel = telescope(lat=args.latitude, lon = args.longitude)

    mapsize = 128
    gls = np.arange(mapsize)*2.0*np.pi/mapsize
    gbs = np.arange(mapsize/2.0)*np.pi/(mapsize/2.0) - np.pi/2

    h1map = np.zeros((mapsize,mapsize//2))
    hitmap = np.zeros((mapsize,mapsize//2))
    beamsize2 = 10.0*np.pi/180.0

    checked_band = set()

    for f in fs:
        print(f)
        hf = h5py.File(f, 'r')
        spec = hf['spectrum']
        times = hf['timestamp']

        # ---- check that the hydrogen line is in this file's band ----------
        # A flowgraph tuned with the line outside its band gives an empty map.
        # The published RTL-SDR procedure produced such files for years.
        # Report the band and skip the file instead of integrating empty sky.
        try:
            f0 = float(hf.attrs['freq_start'])
            df = float(hf.attrs['freq_step'])
            nch = int(spec.shape[-1])
        except Exception:
            f0 = df = nch = None
        if f0 is not None:
            flo, fhi = f0, f0 + nch*df
            key = (round(flo, -3), round(fhi, -3))
            if H1_REST_HZ < flo or H1_REST_HZ > fhi:
                vlo = (H1_REST_HZ - fhi)/H1_REST_HZ*C_KMS
                vhi = (H1_REST_HZ - flo)/H1_REST_HZ*C_KMS
                print("  This file covers %.3f - %.3f MHz, which is %+.0f to "
                      "%+.0f km/s." % (flo/1e6, fhi/1e6, vlo, vhi))
                print("  The 21 cm line is at %.5f MHz (0 km/s), outside the band,"
                      % (H1_REST_HZ/1e6))
                print("  so the recording does not contain the line and nothing "
                      "can be mapped from it.")
                print("  Check freq and samp_rate in the flowgraph against")
                print("  rail.wvu.edu/dspira/Spectrometer_sourceblock_settings.")
                print("  An RTL-SDR needs both samp_rate 2.4e6 and freq 1420.5e6.")
                print("  Setting only the sample rate gives this band.")
                print("  Skipping.")
                hf.close()
                continue
            # Line in band but the preset may not match: warn once per band.
            blo, bhi = win['band']
            if key not in checked_band:
                checked_band.add(key)
                if abs(flo - blo) > 0.5e6 or abs(fhi - bhi) > 0.5e6:
                    print("  NOTE: this file covers %.3f - %.3f MHz, but the "
                          "--sdr %s windows" % (flo/1e6, fhi/1e6, args.sdr))
                    print("  are for %.3f - %.3f MHz. The line is in band, so "
                          "the map will" % (blo/1e6, bhi/1e6))
                    print("  build. Check that --sdr matches the radio.")

        pointing = str(hf.attrs['pointing'])
        print(pointing)
        parsed = parse_pointing(pointing)
        if parsed is None:
            print("  Could not read a pointing from %r. Skipping this file." % pointing)
            print("  " + POINTING_HELP.replace("\n", "\n  "))
            continue
        az_deg, el_deg = parsed
        print("  read azimuth %g deg, elevation %g deg" % (az_deg, el_deg))
        Az = az_deg*np.pi/180.0
        El = el_deg*np.pi/180.0
        ## choose 30s integrations
        # The sink stores timestamps as an (n, 1) dataset. Flatten it, since
        # NumPy 2 rejects int() on a one-element array.
        #
        # The sink writes one timestamp per work() call and repeats it for
        # every vector in that call, so times[1] - times[0] is often zero.
        # Take the cadence from the full span divided by the sample count.
        times = np.asarray(times).reshape(-1)
        ntotal = times.shape[0]
        if ntotal < 2 or times[-1] <= times[0]:
            print("  %s has only one distinct timestamp, so its cadence is unknown" % f)
            print("  and it cannot be averaged into 30 s steps. Skipping.")
            continue
        deltat = float(times[-1] - times[0]) / (ntotal - 1)
        nstep = max(1, int(round(30.0/deltat)))
        print("  %d samples, %g s apart on average, averaging %d per step" % (ntotal, deltat, nstep))
        for k in range(0,ntotal,nstep):
            print(k)
            t = times[k:k+nstep].mean()
            s = spec[k:k+nstep].mean(axis=0)
            fstart = hf.attrs['freq_start']
            fstep = hf.attrs['freq_step']
            flength = s.shape[0]
            freq = np.arange(flength)*fstep + fstart
            #### Apply cal here ####
            s = s/gain - tsys
            #### mask the SDR's DC spike ####
            # The spurious tone sits at the band centre wherever the radio is
            # tuned, so its position comes from the file. A fixed
            # 1419.98-1420.1 MHz mask misses it with the shipped flowgraph
            # (tuned to 1419 MHz) and, with the radio tuned to the line, would
            # leave the tone in the hydrogen integral.
            dc_freq = fstart + (flength * fstep) / 2.0
            rfimask = ((freq > dc_freq - DC_MASK_HALFWIDTH_HZ) &
                       (freq < dc_freq + DC_MASK_HALFWIDTH_HZ))
            #### correct for gain shifts ####
            #mask_correct_gain_fluctuations = ( freq > 1418.5e6) & (freq < 1419.8e6)    #( freq > 1416.0e6) & (freq < 1419.0e6)
            #offset = s[mask_correct_gain_fluctuations].mean()
            mask_polyfit = np.zeros_like(freq, dtype=bool)
            for blo, bhi in win['baseline']:
                mask_polyfit |= (freq > blo) & (freq < bhi)
            mask_polyfit &= ~rfimask
            if mask_polyfit.sum() < 8:
                print("  The baseline windows for --sdr %s are not in this file's" % args.sdr)
                print("  band (%.3f - %.3f MHz). Wrong --sdr setting? Skipping."
                      % (freq[0]/1e6, freq[-1]/1e6))
                break
            fit = np.polyfit(freq[mask_polyfit],s[mask_polyfit],1)
            fit_function = np.poly1d(fit)
            s = s - fit_function(freq)
            s[rfimask] = 0
            #### Integrate neutral hydrogen ####
            galmask = (freq > win['hi'][0]) & (freq < win['hi'][1]) & ~rfimask
            if galmask.sum() < 8:
                print("  The hydrogen window for --sdr %s is not in this file's" % args.sdr)
                print("  band (%.3f - %.3f MHz). Wrong --sdr setting? Skipping."
                      % (freq[0]/1e6, freq[-1]/1e6))
                break
            # Integrate over velocity: multiplying by the channel width in km/s
            # makes this a Riemann sum of T dv. The same sky gives the same
            # number for every radio and vec_length, and calibrated data is in
            # K km/s, the standard integrated-intensity unit (also used by the
            # LightWork memo maps). A plain channel sum scales with the channel
            # count: a 20 K test line gave 308, 616 and 1232 at vec_length
            # 2048, 4096 and 8192, and an RTL-SDR read 4.2 times an Airspy.
            dv_kms = (fstep / H1_REST_HZ) * C_KMS
            intH1 = s[galmask].sum() * dv_kms
            print("integrated power",intH1)
            l,b = azEl2Gal(Az, El, t, tel )
            print("galactic location",l,b)

            #### Find anything within 15 degrees ####
            #### Add to map all within 15 degrees ####
            #center = c.SkyCoord(frame = "galactic", l=l*u.radian,b=b*u.radian)
            for j,b_pix in enumerate(gbs):
                #print(b_pix)
                #c2 = c.SkyCoord(frame = "galactic", l=l*u.radian,b=b_pix*u.radian)
                #sep = center.separation(c2)
                sep = distance(b,l, b_pix, l)
                if sep < beamsize2:
                    for i,l_pix in enumerate(gls):
                        #c2 = c.SkyCoord(frame = "galactic", l=l_pix*u.radian,b=b_pix*u.radian)
                        sep = distance(b,l, b_pix, l_pix)
                        if sep < beamsize2:
                            h1map[i,j] += intH1
                            hitmap[i,j] += 1
            # except:
            #     print("exception!")
            #     pass

    if hitmap.sum() == 0:
        print("")
        print("No usable data: every file was skipped or empty, so there is")
        print("nothing to map. Not writing h1map_drift.csv or hitmap_drift.csv,")
        print("because an all-zero map looks the same as unobserved sky.")
        sys.exit(1)

    np.savetxt(("h1map_drift.csv"), h1map, delimiter="," )
    np.savetxt(("hitmap_drift.csv"), hitmap, delimiter="," )
    print("wrote h1map_drift.csv and hitmap_drift.csv")
