/* -*- c++ -*- */
/*
 * Copyright 2020 DSPIRA.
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

#ifndef INCLUDED_RAIL_DEDISPERSION_H
#define INCLUDED_RAIL_DEDISPERSION_H

#include <gnuradio/rail/api.h>
#include <gnuradio/block.h>

namespace gr {
  namespace rail {

    /*!
     * \brief Dedisperse incoming power spectrum
     * \ingroup rail
     *
     */
    class RAIL_API dedispersion : virtual public gr::block
    {
     public:
      typedef std::shared_ptr<dedispersion> sptr;

      /*!
       * \brief Return a shared_ptr to a new instance of rail::dedispersion.
       *
       * To avoid accidental use of raw pointers, rail::dedispersion's
       * constructor is in a private implementation
       * class. rail::dedispersion::make is the public interface for
       * creating new instances.
       */
      static sptr make(int vec_length, float dms, float f_obs, float bw, float t_int, int nt);
    };

  } // namespace rail
} // namespace gr

#endif /* INCLUDED_RAIL_DEDISPERSION_H */

