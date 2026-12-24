/* -*- c++ -*- */
/* 
 * Copyright 2019 - Quiet Skies LLC -- Glen Langston - glen.i.langston@gmail.com
 * 
 * This is free software;  you can redistribute it and/or modify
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

/* HISTORY
** 26Dec22 DJG Sum in double precision. A spike 50 dB above the others changed the median
** 26Dec22 DJG Take the vectors as they arrive; n long ones do not fit in a buffer
** 26Dec22 DJG No upper limit for n, because of that. Use 3 for smaller numbers
** 26Dec22 DJG Do not change n while vectors are added up
** 21Dec04 GIL Limit decimate to Gnuradio max vector queue
*/

#ifdef HAVE_CONFIG_H
#include "config.h"
#endif

#include <gnuradio/io_signature.h>
#include <stdio.h>
#include <time.h> 
#include "vmedian_impl.h"
#include <iostream>
#include <chrono>
#include <stdexcept>

namespace gr {
  namespace radio_astro {

    vmedian::sptr
    vmedian::make(int vec_length, int n)
    {
      return gnuradio::make_block_sptr<vmedian_impl>(
          vec_length, n);
    }

    /*
     * The private constructor
     */
    vmedian_impl::vmedian_impl(int vec_length, int n)
      : gr::block("vmedian",
		  gr::io_signature::make(1, 1, sizeof(float)*vec_length),
		  gr::io_signature::make(1, 1, sizeof(float)*vec_length)),
        d_vec_length(vec_length),
        d_n(n)
    { if (vec_length < 32 || vec_length > MAX_VLEN)
        throw std::invalid_argument("vmedian: vec_length must be 32 to 16384 channels");
      set_vlen( vec_length);  /* initialize all imput values */
      set_mode( n);
    }

    /*
     * Our virtual destructor.
     */
    vmedian_impl::~vmedian_impl()
    {
    }

    void
    vmedian_impl::forecast (int noutput_items, gr_vector_int &ninput_items_required)
    {
      unsigned ninputs = ninput_items_required.size();
      /* the vectors are added up one at a time, so one is enough to continue */
      for(unsigned int i = 0; i < ninputs; i++)
       	    ninput_items_required[i] = 1;
    }

    void 
    vmedian_impl::set_mode ( int n)
    { gr::thread::scoped_lock guard(d_setlock);

      if (n < 3) {
	fprintf( stderr, "Decimation requires at least 3 vectors\n");
        n = 3;
      }

      fprintf(stderr, "Medianing %d vectors\n", n);
      d_n = n;
      count = 0;    // start a new group
      d_n1 = d_n - 1;
      d_n2 = d_n - 2;
      oneovern2 = 1./float(d_n2);  // Normally median 4 values, so exclude min,max (2)
    } // end of set_mode()
      
    void 
    vmedian_impl::set_vlen ( int invlen)
    { // GNU Radio fixes the length of the vectors when the program starts
      if (invlen != d_vec_length)
	printf("Restart the program to change the vector length from %d to %d\n",
	       d_vec_length, invlen);
    } // end of set_vlen()
      
    int
    vmedian_impl::general_work (int noutput_items,
                       gr_vector_int &ninput_items,
                       gr_vector_const_void_star &input_items,
                       gr_vector_void_star &output_items)
    {
      const float *in = (const float *) input_items[0];
      float *out = (float *) output_items[0];
      int nused = 0, nout = 0;
      gr::thread::scoped_lock guard(d_setlock);

      // add up all waiting vectors, until the output is full
      while (nused < ninput_items[0] && nout < noutput_items)
	{ // every n vectors, one more output is written
	  nout += vmedian( in + nused*d_vec_length, out + nout*d_vec_length);
	  nused++;
	}
      // Tell runtime system how many input items we consumed
      consume_each (nused);

      // Tell runtime system how many output items we produced.
      return nout;
    } // end of vmedian_impl:: general_work
    

    int
    vmedian_impl::vmedian(const float *input, float *output)
    { /* Inputs are an input vector and an output vector of values
	 nout is either 0 or 1, depending on whether the count is complete
       */
      int nout = 0;

      if ( count == 0) 
	{ for(int j=0; j < vlen; j++)
	    { vsum[j] = vmin[j] = vmax[j] = input[j];
	    }	  
	  count = 1;
	}
      else if (count < d_n1) 
	{ 
	  for(int j=0; j < vlen; j++)
	    { vsum[j] += input[j];
	      if (input[j] > vmax[j])
		vmax[j] = input[j];
	      else if (input[j] < vmin[j])
		vmin[j] = input[j];
	    }
	  count += 1;
	}
      else {  /* if here, count is full, time to complete the median */
	  for(int j=0; j < vlen; j++)
	    { if (input[j] > vmax[j])
		output[j] = vsum[j] - vmin[j];
	      else if (input[j] < vmin[j])
		output[j] = vsum[j] - vmax[j];
	      else { /* else neither min nor max, must add to sum */
		vsum[j] += input[j];
		output[j] = vsum[j] - vmax[j] - vmin[j];
	      } /* end else neither min nor max */
	    } /* end for all channels */
	  // finally scale by number of vectors averaged
	  for(int j=0; j < vlen; j++)
	     output[j] *= oneovern2;
	  nout = 1;
	  count = 0;
      } /* end else final count */

      return nout;
    } // end of vmedian_impl::vmedian()

  } /* namespace radio_astro */
} /* namespace gr */

