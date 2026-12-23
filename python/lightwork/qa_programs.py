# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the programs and their settings files. They run without a receiver."""
import ast
import configparser
import inspect
from pathlib import Path
import unittest

from gnuradio import lightwork

PROGRAMS = Path(__file__).resolve().parents[2] / "programs"


class Programs(unittest.TestCase):
    ARGUMENTS = {"detect": 6, "vmedian": 2}    # C++ blocks have no Python signature

    def test_programs_call_the_blocks_correctly(self):
        programs = sorted(PROGRAMS.glob("*.py"))
        self.assertEqual(len(programs), 40)
        for path in programs:
            tree = ast.parse(path.read_text())
            for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
                function = call.func
                if isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name) \
                        and function.value.id == "lightwork":
                    block = getattr(lightwork, function.attr)
                    count = self.ARGUMENTS.get(function.attr) or len(inspect.signature(block.__init__).parameters) - 1
                    self.assertEqual(len(call.args), count, f"{path.name} line {call.lineno}: {function.attr}")

    def test_typed_settings_reach_the_files(self):
        setters = {"ra_ascii_sink": {"Frequency": "set_frequency", "Bandwidth": "set_bandwidth", "observer": "set_observers"},
                   "ra_integrate": {"Frequency": "set_frequency", "Bandwidth": "set_bandwidth", "observer": "set_observers"},
                   "ra_event_sink": {"Frequency": "set_frequency", "Bandwidth": "set_sample_rate", "observer": "set_observer"}}
        for path in sorted(PROGRAMS.glob("Nsf*.py")):
            if path.stem in ("NsfPing", "NsfSdrplayTest80"):    # tests with fixed settings
                continue
            tree = ast.parse(path.read_text())
            functions = {}    # some programs have both set_observer and set_Observer
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions[node.name.lower()] = functions.get(node.name.lower(), "") + ast.unparse(node).lower()
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) \
                        and getattr(node.value.func, "attr", "") in setters:
                    block = ast.unparse(node.targets[0])
                    for variable, setter in setters[node.value.func.attr].items():
                        self.assertIn(f"{block}.{setter}(self.{variable})".lower(), functions["set_" + variable.lower()],
                                      f"{path.name}: {node.value.func.attr} keeps the old {variable}")

    def test_programs_run_on_any_number_of_cores(self):
        for path in sorted(PROGRAMS.glob("*.py")):
            self.assertNotIn("set_processor_affinity", path.read_text(), path.name)

    def test_noise_does_not_trigger_events(self):
        for path in sorted(PROGRAMS.glob("*.conf")):
            settings = configparser.ConfigParser()
            settings.read(path)
            for name in ("nsigma", "nsimga"):    # some programs use the second spelling
                self.assertGreaterEqual(settings.getfloat("main", name, fallback=5.), 5., path.name)

    def test_settings_files_exist(self):
        for path in sorted(PROGRAMS.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Assign) and getattr(node.targets[-1], "id", "") == "ObsName":
                    for suffix in (".conf", ".not"):
                        self.assertTrue((PROGRAMS / (node.value.value + suffix)).is_file(), f"{path.name} needs {node.value.value}{suffix}")


if __name__ == "__main__":
    unittest.main()
