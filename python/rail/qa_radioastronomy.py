#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import datetime
from pathlib import Path

import numpy as np
from gnuradio import gr_unittest
from gnuradio.rail import angles, radioastronomy

from qa_helpers import RunInScratchFolder, read_file

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "nsf" / "example-spectra"


class qa_radioastronomy(gr_unittest.TestCase):

    def test_sky_positions_can_be_calculated(self):
        self.assertTrue(radioastronomy.ephemOK, "install python3-ephem")

    def test_example_spectra_can_be_read(self):
        files = sorted(EXAMPLES.glob("*.*"))
        self.assertEqual(len(files), 17)
        for path in files:
            spectrum = read_file(str(path))
            self.assertEqual(spectrum.nChan, 1024, path.name)
            self.assertEqual(spectrum.bandwidthHz, 3.e6, path.name)
            self.assertEqual(spectrum.telel > 0, path.suffix == ".ast", path.name)
            self.assertGreater(np.min(spectrum.ydataA[:1024]), 0.)

    def test_a_known_position_is_found_again(self):
        import ephem
        for ra, dec in ((279.2347, 38.7837), (30., -.5), (266.4, -28.9), (283.2, 0.)):
            spectrum = radioastronomy.Spectrum()
            spectrum.tellon, spectrum.tellat, spectrum.telelev = -79.84, 38.43, 800.
            for hour in range(0, 24, 3):
                spectrum.utc = datetime.datetime(2026, 12, 23, hour)
                observer = ephem.Observer()
                observer.lon, observer.lat, observer.elevation = "-79.84", "38.43", 800.
                observer.date = spectrum.utc
                star = ephem.FixedBody()
                star._ra, star._dec = np.radians(ra), np.radians(dec)
                star.compute(observer)
                if star.alt < .2:
                    continue
                spectrum.telaz, spectrum.telel = np.degrees(star.az), np.degrees(star.alt)
                spectrum.azel2radec()
                galactic = ephem.Galactic(ephem.Equatorial(np.radians(ra), np.radians(dec)))
                self.assertAlmostEqual(spectrum.ra, ra, delta=.01)
                self.assertAlmostEqual(spectrum.dec, dec, delta=.01)
                self.assertAlmostEqual(spectrum.gallat, np.degrees(galactic.lat), delta=.01)

    def test_small_negative_angles_keep_their_sign(self):
        for text, degrees in (("-00:30:00", -.5), ("00:30:00", .5), ("-79:30:00", -79.5), ("-118.25", -118.25)):
            self.assertAlmostEqual(angles.str2deci(text), degrees)
            self.assertAlmostEqual(angles.str2deci(angles.fmt_angle(degrees, s1=":", s2=":")), degrees)

    def test_the_angles_of_this_package_are_used(self):
        self.assertIs(radioastronomy.angles, angles)

    def test_position_strings(self):
        for text in ("12 22 54.899 +15 49 20.57", "12.38191638888889 15.822380555555556"):
            np.testing.assert_allclose(angles.pposition(text), (12.38191638888889, 15.822380555555556))


class qa_files(RunInScratchFolder):

    def test_values_in_a_file_are_kept(self):
        spectrum = radioastronomy.Spectrum(nChan=4)
        names = ("tSys", "tRx", "tRms", "tint", "KperC", "gainFactor", "telSizeAm", "telSizeBm", "etaA", "etaB",
                 "polAngle", "telelev", "tellat", "tellon", "nave", "nmedian", "count", "fft_rate")
        for value, name in enumerate(names, 11):
            setattr(spectrum, name, value)
        spectrum.write_ascii_file("./", "Values.not")
        read = read_file("Values.not")
        for value, name in enumerate(names, 11):
            self.assertAlmostEqual(getattr(read, name), value, msg=name)

    def test_sidereal_time_is_read_in_degrees(self):
        spectrum = radioastronomy.Spectrum(nChan=4)
        spectrum.lst = 187.5
        spectrum.write_ascii_file("./", "Time.ast")
        self.assertAlmostEqual(read_file("Time.ast").lst, 187.5)

    def test_channel_width(self):
        spectrum = radioastronomy.Spectrum(nChan=1024)
        spectrum.bandwidthHz = 3.e6
        spectrum.write_ascii_file("./", "Width.ast")
        self.assertEqual(read_file("Width.ast").deltaFreq, 3.e6 / 1024)

    def test_two_spectra_in_a_file(self):
        spectrum = radioastronomy.Spectrum(nChan=8)
        spectrum.nSpec = 2
        spectrum.ydataA, spectrum.ydataB = np.arange(8.), np.arange(8.) + 10.
        spectrum.write_ascii_file("./", "Two.ast")
        read = read_file("Two.ast")
        np.testing.assert_array_equal(read.ydataA[:8], spectrum.ydataA)
        np.testing.assert_array_equal(read.ydataB[:8], spectrum.ydataB)


if __name__ == '__main__':
    gr_unittest.main()
