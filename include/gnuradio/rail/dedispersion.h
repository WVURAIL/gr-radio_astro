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
     * \brief Line up the channels of a dispersed pulse and add them.
     * \ingroup rail
     *
     * The input is a stream of frames. A frame is one vector with nt power
     * spectra of vec_length channels, one after the other, with the lowest
     * frequency first. The output is one vector for each frame: the sum of all
     * channels at each of the nt times. A pulse appears at the time when it
     * arrives in the lowest channel. The channels are shifted in a circle, so
     * what leaves the frame at the end comes back at the start.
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
       *
       * \param vec_length number of channels in a spectrum
       * \param dms dispersion measure in pc/cm^3
       * \param f_obs center frequency in MHz
       * \param bw bandwidth in MHz
       * \param t_int time from one spectrum to the next in ms, more than 0
       * \param nt number of spectra in a frame
       */
      static sptr make(int vec_length, float dms, float f_obs, float bw, float t_int, int nt);
    };

  } // namespace rail
} // namespace gr

#endif /* INCLUDED_RAIL_DEDISPERSION_H */

