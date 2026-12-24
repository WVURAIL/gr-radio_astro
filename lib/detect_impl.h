/* -*- c++ -*- */
/* 
 * Copyright 2019 - Quiet Skies LLC -- Glen Langston - glen.i.langston@gmail.com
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
/* HISTORY */
/* 21MAR24 GIL reduce maximum buffer size */

#ifndef INCLUDED_RADIO_ASTRO_DETECT_IMPL_H
#define INCLUDED_RADIO_ASTRO_DETECT_IMPL_H

#include <gnuradio/radio_astro/detect.h>
#include <algorithm>
#include <vector>

#ifndef TIME_UTC                   // must define utc time flag
#define TIME_UTC    1
#endif

#define MAX_VLEN 16384    // longest vector, in samples
#define MIN_BUFF 4096L    // the circular buffer is never shorter than this
#define MIN_BW 1000.      // smallest bandwidth, in Hz.  A smaller number is probably in MHz

// constants for calculating Modified Julian Date
#define DaysPer400Years   (365L*400 + 97)
#define DaysPer100Years   (365L*100 + 24)
#define DaysPer4Years     (365*4    +  1)
#define DaysPer1Year      365
#define MonthsPerYear     12
#define MonthsPer400Years (12*400)
#define MonthMarch        3
#define mjdOffset         (678881  /* Epoch Nov 17, 1858 */)

static const short DaysMarch1ToBeginingOfMonth[12] = { 
  0, 
  31, 
  31 + 30, 
  31 + 30 + 31, 
  31 + 30 + 31 + 30, 
  31 + 30 + 31 + 30 + 31, 
  31 + 30 + 31 + 30 + 31 + 31,
  31 + 30 + 31 + 30 + 31 + 31 + 30,
  31 + 30 + 31 + 30 + 31 + 31 + 30 + 31,
  31 + 30 + 31 + 30 + 31 + 31 + 30 + 31 + 30, 
  31 + 30 + 31 + 30 + 31 + 31 + 30 + 31 + 30 + 31,
  31 + 30 + 31 + 30 + 31 + 31 + 30 + 31 + 30 + 31 + 31 };

namespace gr {
  namespace radio_astro {

    class detect_impl : public detect
    {
     private:
      // values computed in this block
      int d_vec_length = 2048;
      float d_dms = 4.0;
      float d_f_obs = 1.;
      float d_bw = 1.;
      float d_t_int = 0.;
      int d_nt = 1;
      int vlen = d_vec_length;
      int vlen2 = vlen/2;
      double nsigma = 4.0;
      double peak = 0;        // peak, rms and date/time of detected event
      double rms = 0;         // rms of values in circular buffer
      double mjd = 0;         // modified Julian Date of event
      long buffsize = std::max(MIN_BUFF, 2L*d_vec_length); // room for two vectors
      std::vector<gr_complex> circular = std::vector<gr_complex>(buffsize);
      std::vector<float> circular2 = std::vector<float>(buffsize); // input samples**2
      long inext = 0;         // next place for a sample in buffer
      long inext2 = vlen2 + 1;   // place to check for new peak
      long imax2 = 0;         // index to last maximum
      double max2 = 0;        // max value squared so far
      double sum2 = 0;        // sum of values squared
      double rms2 = 0;        // rms squared of values in circular buffer
      long nsum = 0;          // count of samples in current sum
      long nmaxcount = vlen;  // count of samples until detection restarts
      double oneovern = 1./double(nmaxcount);
      bool bufferfull = false;// assume buffer is not full 
      double nsigma_rms = 0;  // comparision value for event detection
      std::vector<gr_complex> samples = std::vector<gr_complex>(d_vec_length); // output event buffer
      bool initialized = 0;   // flag initializing output
      long printcount = 0;    // limit print messages
      unsigned long vcount = 0; // count of vectors processed
      unsigned long logvcount = 0; // count of last logged mjd
      long eventoffset = 0;     // index of event in block
      double dt0 = 0.;          // extimate sample delay from 1st != 0  vector
      long nzero = 0;           // count zero vectors for dt0 estimate
      double mjd0 = 0.;         // save MJD of current day
      long lastday = 0;         // store last day to determine new mjd0 calc
      long ecount = 0;          // count of events detected
     public:
      detect_impl(int vec_length,float dms, float f_obs, float bw, float t_int, int nt);
      ~detect_impl();

      // Where all the action really happens
      void forecast (int noutput_items, gr_vector_int &ninput_items_required);

      //      set nsigma for a detection;
      void set_dms( float dms);

      //      set the bandwidth, in Hz
      void set_bw( float bw);

      //      set the frequency, in Hz
      void set_freq( float f_obs);

      void set_dt( float t_int);
      
      void set_mode( int nt);

      void set_vlen( int vec_length);
      
      int update_buffer();

      int event(const long ninputs, const gr_complex *input, gr_complex *output);

      int general_work(int noutput_items,
           gr_vector_int &ninput_items,
           gr_vector_const_void_star &input_items,
           gr_vector_void_star &output_items);

      /* function for Modified Julian Date (MJD) */
      long ymd_to_mjd(int year, int month, int day);      

      /* more accurate function for Modified Julian Date (MJD) */
      long ymd_to_mjd_x(int year, int month, int day);      

      double get_mjd();

      double get_utc();

      double get_mjdutc( double * utc); // returns long MJD

      void split_time( double utc, double * day, double * fraction);

      void tag( long i, const char * key, const pmt::pmt_t &value);
    }; 
  } // namespace radio_astro
} // namespace gr

#endif /* INCLUDED_RADIO_ASTRO_DETECT_IMPL_H */
