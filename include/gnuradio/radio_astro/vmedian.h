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

#ifndef INCLUDED_RADIO_ASTRO_VMEDIAN_H
#define INCLUDED_RADIO_ASTRO_VMEDIAN_H

#include <gnuradio/radio_astro/api.h>
#include <gnuradio/block.h>

namespace gr {
  namespace radio_astro {

    /*!
     * \brief Vector Median of several vectors.
     * \ingroup radio_astro
     *
     * \details
     * Each output channel is the sum of N input values minus the lowest and
     * the highest, divided by N - 2.  Short interference is removed.
     * For 3 or 4 vectors this is exactly the median of the values.
     *
     * input:
     * vector of floating point samples
     * parameters
     * 1. Vector length, 32 to 16384
     * 2. N Number of vectors to median, 3 or more.  This is the decimation rate
     * output:
     * 1: Vector of floating point samples, one for each N input vectors
     */
    class RADIO_ASTRO_API vmedian : virtual public gr::block
    {
     public:
      typedef std::shared_ptr<vmedian> sptr;

      /*!
       * \brief Return a shared_ptr to a new instance of radio_astro::vmedian.
       *
       * To avoid accidental use of raw pointers, radio_astro::vmedian's
       * constructor is in a private implementation
       * class. radio_astro::vmedian::make is the public interface for
       * creating new instances.
       */

      static sptr make(int vec_length, int n);

      /*!
       * \brief The vector length can not change.  This only reports a different length
       */
      virtual void set_vlen(int vec_length) = 0;

      /*!
       * \brief Set the number of vectors to median, 3 or more, and start a new group
       */
      virtual void set_mode(int n) = 0;
    };

  } // namespace radio_astro
} // namespace gr

#endif /* INCLUDED_RADIO_ASTRO_VMEDIAN_H */

