/*
 * Copyright 2021 Free Software Foundation, Inc.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

// Makes the two C++ blocks available in Python.

#include "detect.h"
#include "vmedian.h"

#include <pybind11/pybind11.h>

namespace py = pybind11;

PYBIND11_MODULE(lightwork_python, m)
{
    // GNU Radio's own module defines the base classes.
    py::module::import("gnuradio.gr");

    using gr::lightwork::detect;
    py::class_<detect, gr::block, gr::basic_block, std::shared_ptr<detect>>(m, "detect")
        .def(py::init(&detect::make),
             py::arg("vec_length"), py::arg("dms"), py::arg("f_obs"),
             py::arg("bw"), py::arg("t_int"), py::arg("nt"))
        .def("set_vlen", &detect::set_vlen, py::arg("vec_length"))
        .def("set_dms", &detect::set_dms, py::arg("dms"))
        .def("set_bw", &detect::set_bw, py::arg("bw"))
        .def("set_freq", &detect::set_freq, py::arg("freq"))
        .def("set_dt", &detect::set_dt, py::arg("t_int"))
        .def("set_mode", &detect::set_mode, py::arg("nt"));

    using gr::lightwork::vmedian;
    py::class_<vmedian, gr::block, gr::basic_block, std::shared_ptr<vmedian>>(m, "vmedian")
        .def(py::init(&vmedian::make), py::arg("vec_length"), py::arg("n"))
        .def("set_vlen", &vmedian::set_vlen, py::arg("vec_length"))
        .def("set_mode", &vmedian::set_mode, py::arg("n"));
}
