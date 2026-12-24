/* -*- c++ -*- */
/*
 * Copyright 2020 Quiet Skies LLC -- Glen Langston - glen.i.langston@gmail.com.
 *
 * This is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 3, or (at your option)
 * any later version.
 *
 * This software is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this software; see the file COPYING.  If not, write to
 * the Free Software Foundation, Inc., 51 Franklin Street,
 * Boston, MA 02110-1301, USA.
 */

#ifndef INCLUDED_RADIO_ASTRO_DETECT_H
#define INCLUDED_RADIO_ASTRO_DETECT_H

#include <gnuradio/radio_astro/api.h>
#include <gnuradio/block.h>

namespace gr {
  namespace radio_astro {

    /*!
     * \brief Event Detection by comparison of signal to RMS Noise level.
     * \ingroup radio_astro
     *
     * \details
     * event detection: fill a circular buffer with complex samples and
     * search for peaks nsigma above the RMS of the data stream
     *
     * input:
     * complex vector of I/Q samples
     * parameters
     * 1. Vector length, 32 to 16384
     * 2. Number of sigma to declare an event
     * 3. Center frequency (Hz), only reported
     * 4. Bandwidth (Hz), 1000 or more, used to unwind the time of the event in circular buffer
     * 5. Sample delay (s), only reported
     * 6. Mode: 0: Monitor, just pass input data,
     *          any other number: Detect events
     * output:
     * 1: Vector of complex I/Q samples.  Each event is output once, with its
     *    peak in the middle.  The first vector is the start of the data, without tags
     * Events have these tags:
     * MJD      Modified Julian Date of the event
     * UTC      fraction of the day, more precise than in MJD
     * PEAK     peak intensity
     * RMS      RMS of data stream near event
     * EVECTOR, ENV, VOFFSET, EOFFSET  place of the event in the data stream
     * Now and then a vector also has the tags VMJD, VUTC, VCOUNT, NV and VOFFSET,
     * with the time and the count of the input vectors
     */
    class RADIO_ASTRO_API detect : virtual public gr::block
    {
     public:
      typedef std::shared_ptr<detect> sptr;

      /*!
       * \brief Return a shared_ptr to a new instance of radio_astro::detect.
       *
       * To avoid accidental use of raw pointers, radio_astro::detect's
       * constructor is in a private implementation
       * class. radio_astro::detect::make is the public interface for
       * creating new instances.
       */
      static sptr make(int vec_length, float dms, float f_obs, float bw, float t_int, int nt);

      //! \brief Set the number of sigma to declare an event
      virtual void set_dms(float dms) = 0;

      //! \brief Set the bandwidth (Hz)
      virtual void set_bw(float bw) = 0;

      //! \brief Set the center frequency (Hz)
      virtual void set_freq(float f_obs) = 0;

      //! \brief Set the sample delay (s)
      virtual void set_dt(float t_int) = 0;

      //! \brief Set the mode, 0: monitor, any other number: detect events
      virtual void set_mode(int nt) = 0;

      //! \brief The vector length can not change.  This only reports a different length
      virtual void set_vlen(int vec_length) = 0;
    };

  } // namespace radio_astro
} // namespace gr

#endif /* INCLUDED_RADIO_ASTRO_DETECT_H */

