#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 WVU Radio Astronomy Instrumentation Laboratory.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
"""Checks of the block definitions that GNU Radio Companion reads (the folder grc)."""

from importlib.util import find_spec
import inspect
import os
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch

import yaml
from gnuradio import gr, gr_unittest, rail

try:
    from gnuradio.grc.core import platform as companion
except ImportError:
    companion = None

GRC = Path(__file__).resolve().parents[2] / "grc"
OLD_NAMES = """chart_recorder comparator correlate csv_filesink dedispersion detect hdf5_sink integration
    png_print_spectrum powerSpectrum ra_ascii_sink ra_event_log ra_event_sink ra_integrate ra_vave
    ra_vmedian running_norm_std systemp_calibration triggered_save_csv vector_moving_average vmedian""".split()
# Old names that changed: the new name and the new names of the parameters
CHANGED = {
    "powerSpectrum": ("power_spectrum", {}),
    "ra_ascii_sink": ("ascii_sink", {}),
    "ra_event_log": ("event_log", {}),
    "ra_event_sink": ("event_sink", {}),
    "ra_integrate": ("calibrated_integration", {}),
    "ra_vave": ("integration", {"decimate": "n_integrations", "vlen": "vec_length"}),
    "ra_vmedian": ("vmedian", {"decimate": "n", "vlen": "vec_length"}),
}


def load(folder):
    """Return the definitions in a folder as {file name without .block.yml: definition}."""
    return {path.name[:-len(".block.yml")]: yaml.safe_load(path.read_text(encoding="utf-8"))
            for path in sorted(folder.glob("*.block.yml"))}


def make_arguments(definition):
    """Return the function in rail and the list of its arguments, as the make line has them."""
    function, arguments = re.fullmatch(r"rail\.(\w+)\((.*)\)", definition["templates"]["make"]).groups()
    return function, re.split(r",\s*", arguments)


def argument_names(function):
    """Return the names of the arguments of a block."""
    if inspect.isfunction(function.__init__):
        return list(inspect.signature(function).parameters)
    header = GRC.parent / "include/gnuradio/rail" / (function.__name__ + ".h")
    return re.findall(r"(\w+)[,)]", re.search(r"static sptr\s+make\((.*?\));", header.read_text(), re.DOTALL).group(1))


class qa_definitions(gr_unittest.TestCase):

    def setUp(self):
        self.new = load(GRC)
        self.old = load(GRC / "deprecated")

    def test_new_names(self):
        blocks = {name for name, value in vars(rail).items() if hasattr(value, "work") or hasattr(value, "general_work")
                  or hasattr(value, "to_basic_block")}
        self.assertEqual({"rail_" + name for name in blocks}, set(self.new))
        installed = (GRC / "CMakeLists.txt").read_text()
        for name, definition in self.new.items():
            with self.subTest(name):
                self.assertEqual(definition["id"], name)
                self.assertEqual("rail_" + make_arguments(definition)[0], name)
                self.assertEqual(definition["templates"]["imports"], "from gnuradio import rail")
                self.assertTrue(definition["category"].startswith("[RAIL]/"))
                self.assertRegex(installed, rf"\s{name}\.block\.yml\s")

    def test_new_definitions_are_explained(self):
        for name, definition in self.new.items():
            with self.subTest(name):
                self.assertGreater(len(definition["documentation"].splitlines()), 2)
                for parameter in definition["parameters"]:
                    self.assertNotIn("_", parameter["label"])
                    self.assertIn("default", parameter)

    def test_parameters_reach_the_argument_with_their_name(self):
        for name, definition in self.new.items():
            function, arguments = make_arguments(definition)
            names = argument_names(getattr(rail, function))
            self.assertLessEqual(len(arguments), len(names), name)
            for argument, expected in zip(arguments, names):
                with self.subTest(name, argument=expected):
                    given = re.fullmatch(r"\$\{(\w+)\}", argument).group(1)
                    if given in names:
                        self.assertEqual(given, expected)

    def test_old_names(self):
        self.assertEqual(set(self.old), {"old_radio_astro_" + name for name in OLD_NAMES})
        for name, definition in self.old.items():
            with self.subTest(name):
                self.assertEqual("old_" + definition["id"], name)
                self.assertEqual(definition["flags"], ["python", "deprecated"])
                self.assertEqual(definition["category"], "[RAIL]/Deprecated")
                self.assertTrue(definition["label"].endswith(" (old name)"))

    def test_old_names_build_the_same_blocks(self):
        for old_name in OLD_NAMES:
            new_name, changed = CHANGED.get(old_name, (old_name, {}))
            text = (GRC / "deprecated" / f"old_radio_astro_{old_name}.block.yml").read_text(encoding="utf-8")
            for before, after in changed.items():
                text = re.sub(rf"(\$\{{|id: ){before}\b", rf"\g<1>{after}", text)
            # These two also take 4.0, see the next test.
            if old_name in ("ra_vave", "ra_vmedian"):
                text = re.sub(r"int\((\$\{\w+\})\)", r"\1", text)
            old, new = yaml.safe_load(text), self.new["rail_" + new_name]
            with self.subTest(old_name):
                self.assertEqual(old["templates"]["imports"], new["templates"]["imports"])
                function, arguments = make_arguments(old)
                new_function, new_arguments = make_arguments(new)
                self.assertEqual(function, new_function)
                # A setting that came later is at the end and has a default in the block.
                self.assertEqual(arguments, new_arguments[:len(arguments)])
                types = {parameter["id"]: parameter["dtype"] for parameter in old["parameters"]}
                new_types = {parameter["id"]: parameter["dtype"] for parameter in new["parameters"]}
                self.assertEqual(types, {id: new_types.get(id) for id in types})
                self.assertLessEqual(set(old["templates"].get("callbacks", [])),
                                     set(new["templates"].get("callbacks", [])))
                for side in ("inputs", "outputs"):
                    ports, new_ports = ([(port.get("dtype"), port.get("vlen", 1), port.get("multiplicity", 1))
                                         for port in definition.get(side, [])] for definition in (old, new))
                    self.assertEqual(ports, new_ports)

    def test_old_averages_take_a_count_from_a_slider(self):
        # A slider or a settings file gives the count as 4.0. ra_vave and ra_vmedian accepted that.
        for name in ("ra_vave", "ra_vmedian"):
            templates = self.old["old_radio_astro_" + name]["templates"]
            make, callback = [text.replace("${vlen}", "64").replace("${decimate}", "4.0")
                              for text in (templates["make"], *templates["callbacks"])]
            with self.subTest(name):
                block = eval(make, {"rail": rail})
                eval("block." + callback, {"block": block})


@unittest.skipIf(companion is None, "GNU Radio Companion is not installed")
class qa_companion(gr_unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def flow_graph(self, *folders):
        """Return an empty flowgraph of a Companion that reads the definitions in the folders."""
        cache = companion.Cache
        with patch.object(companion, "Cache", lambda filename, *args, **kwargs:
                          cache(str(self.folder / "cache.json"), *args, **kwargs)):
            platform = companion.Platform(name="qa", version=gr.version(), prefs=gr.prefs(),
                                          version_parts=(gr.major_version(), gr.api_version(), gr.minor_version()))
            # Of GNU Radio's own definitions, a flowgraph needs only its options.
            own = Path(gr.prefix()) / "share/gnuradio/grc/blocks"
            options = [own / "options.block.yml", *own.glob("*.workflow.yml")]
            platform.build_library([str(path) for path in (*options, *folders)])
        return platform.make_flow_graph()

    def add(self, graph, name):
        """Add a block with its defaults and return its make line and its callbacks."""
        block = graph.new_block(name)
        block.params["id"].set_value(name)
        graph.rewrite()
        graph.validate()
        for parameter in block.params.values():
            self.assertEqual(list(parameter.iter_error_messages()), [], parameter.key)
        return block.templates.render("make"), block.templates.render("callbacks")

    def test_defaults_build_blocks_and_callbacks_work(self):
        graph = self.flow_graph(GRC)
        # Some blocks open their files when they are made.
        (self.folder / "work").mkdir()
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.folder / "work")
        for name in load(GRC):
            if name == "rail_hdf5_sink" and find_spec("h5py") is None:
                continue
            with self.subTest(name):
                make, callbacks = self.add(graph, name)
                block = eval(make, {"rail": rail})
                for callback in callbacks:
                    eval("block." + callback, {"block": block})

    def test_settings_of_zero_are_shown_as_errors(self):
        for name, setting in (("vector_moving_average", "averaging_length"), ("running_norm_std", "running_length"),
                              ("triggered_save_csv", "save_length"), ("dedispersion", "t_int")):
            for block_name in ("rail_" + name, "radio_astro_" + name):
                with self.subTest(block_name):
                    graph = self.flow_graph(GRC, GRC / "deprecated")
                    self.add(graph, block_name)
                    block = graph.get_block(block_name)
                    errors = {}
                    for value in ("1", "0"):
                        block.params[setting].set_value(value)
                        graph.rewrite()
                        graph.validate()
                        errors[value] = [message for message in block.get_error_messages() if setting in message]
                    self.assertEqual((len(errors["1"]), len(errors["0"])), (0, 1), errors)

    def test_blocks_of_gr_radio_astro_are_used_if_it_is_installed(self):
        installed = self.folder / "blocks"
        installed.mkdir()
        for path in GRC.glob("**/*.block.yml"):
            shutil.copy(path, installed)
        name = "radio_astro_comparator"
        self.assertEqual(self.add(self.flow_graph(installed), name)[0], "rail.comparator(1000)")
        # A stand-in for the definition of gr-radio_astro, which has the same id
        (installed / (name + ".block.yml")).write_text(
            (GRC / "deprecated" / f"old_{name}.block.yml").read_text().replace("${level}", "2 * ${level}"))
        self.assertEqual(self.add(self.flow_graph(installed), name)[0], "rail.comparator(2 * 1000)")


if __name__ == '__main__':
    gr_unittest.run(qa_definitions)
