# SPDX-License-Identifier: GPL-3.0-or-later
"""Conversion between Modified Julian Dates (MJD) and UTC datetimes."""
import datetime

EPOCH = datetime.datetime(1858, 11, 17)


def mjd_to_datetime(day, fraction=0.):
    """Return the datetime of an MJD. Give the fraction of the day separately to keep microseconds."""
    return EPOCH + datetime.timedelta(days=day) + datetime.timedelta(days=fraction)


def datetime_to_mjd(utc):
    """Return the MJD of a UTC datetime."""
    return (utc - EPOCH) / datetime.timedelta(days=1)
