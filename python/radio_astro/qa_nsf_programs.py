# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the programs and their settings files. They run without a receiver or a screen.

Each program starts with stand-ins for its window and its receiver, but with the real blocks that
write the files. The test then types in the boxes and reads what the files say.
"""
import ast
import builtins
import configparser
import contextlib
import inspect
import io
import os
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from gnuradio import eng_notation, radio_astro

PROGRAMS = Path(__file__).resolve().parents[2] / "examples" / "nsf"
OBSERVING = [path for path in sorted(PROGRAMS.glob("Nsf*.py"))
             if path.stem not in ("NsfPing", "NsfSdrplayTest80")]    # those have fixed settings
FILES = {"ascii_sink": radio_astro.ascii_sink, "event_sink": radio_astro.event_sink}

# settings in the .conf file, all different. The gains and the FFT size are in the lists of the programs for 6 MHz.
START = {"observers": "50% Ada", "observer": "50% Ada", "telescope": "Horn 100% cardboard", "device": "radio=1,bias=0",
         "frequency": 1419.5e6, "bandwidth": 3.5e6, "azimuth": 75., "elevation": 45., "gain1": 21., "gain2": 14.,
         "gain3": 12., "ifattn": 33., "nsigma": 7.3, "nsimga": 7.3, "nave": 25, "fftsize": 512, "samplesize": 512}
# what is typed in the boxes, by the text in front of them
TYPED = {"Who": "Grace 9%", "Tel": "Horn %d", "Dev": "radio=2,name=%s", "Freq. Hz": "1421.25M", "Frequency": "1421.25e6",
         "Bandwidth": "2500000", "Azimuth": "85", "Elevation": "35", "Gain1": "19", "Gain2": "17", "Gain3": "15",
         "IF_attn": "44", "N Sigma": "8.1", "N_Ave.": "30"}
# the line of the files for each box
LINES = {"Who": "observer", "Tel": "site", "Dev": "device", "Freq. Hz": "centerFreqHz", "Frequency": "centerFreqHz",
         "Bandwidth": "bandwidthHz", "Azimuth": "telaz", "Elevation": "telel"}


class Fake:
    """Accepts every call, and remembers the last value given to each function."""

    def __init__(self, *args, **kwargs):
        self.args, self.calls, self.record = args, {}, None

    def __call__(self, *args, **kwargs):
        if self.record:
            self.record(args)
        return Fake(*args)

    def __iter__(self):
        return iter(())

    def __getitem__(self, key):
        return self

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def record(args):
            self.calls[name + args[1] if name == "set_gain" and isinstance(args[1], str) else name] = args
        function = Fake()
        function.record = record
        return function


class Signal:
    def connect(self, function):
        self.send = function


class Module:
    """A stand-in module. Names that it does not have are Fakes."""

    def __init__(self, **names):
        self.__dict__.update(names)

    def __getattr__(self, name):
        return Fake()


def make_modules(boxes, used):
    """Return the modules for one program. It adds its boxes and its blocks to the two dictionaries."""

    class Label(Fake):
        pass

    class ToolBar(Fake):
        def addWidget(self, widget):
            if isinstance(widget, Label):
                self.text = widget.args[0].strip(": ")
            else:
                boxes[self.text] = widget.type

    class LineEdit(Fake):
        def __init__(self, text=""):
            super().__init__()
            self.now, self.returnPressed, self.editingFinished = text, Signal(), Signal()

        def text(self):
            return self.now

        def type(self, text):
            self.now = text
            (self.returnPressed if hasattr(self.returnPressed, "send") else self.editingFinished).send()

    class ComboBox(Fake):
        def __init__(self, *args):
            super().__init__()
            self.items, self.currentIndexChanged = [], Signal()

        def addItem(self, text):
            self.items.append(text)

        def type(self, text):
            self.currentIndexChanged.send(self.items.index(text))

    class CheckBox(Fake):
        def __init__(self, *args):
            super().__init__()
            self.stateChanged = Signal()

    class Window:
        pass

    class TopBlock(Fake):
        pass

    class WebControl(Fake):
        def add_callback(self, function):
            if len(inspect.signature(function).parameters) != 3:
                raise ValueError("Callback functions must have signature func(attr, old, new)")    # as Bokeh does

    class TextBox(WebControl):
        def __init__(self, widgets, value, label):
            super().__init__()
            self.label = label.strip(": ")

        def add_callback(self, function):
            super().add_callback(function)
            boxes[self.label] = lambda text: function("value", None, text)

    def range_widget(values, function, label, *args):
        boxes[label] = lambda text: function(float(text))
        return Fake()

    def receiver(*args, **kwargs):
        used["receiver"] = Fake(*args, *kwargs.values())
        return used["receiver"]

    def remember(name):
        def make(*args):
            used[name] = FILES[name](*args) if name in FILES else Fake(*args)
            return used[name]
        return make

    qt = Module(QWidget=Window, QToolBar=ToolBar, QLabel=Label, QLineEdit=LineEdit, QComboBox=ComboBox,
                QCheckBox=CheckBox, qVersion=lambda: "5.15.0")
    package = Module(gr=Module(top_block=TopBlock, sizeof_gr_complex=8, sizeof_float=4),
                     eng_notation=eng_notation, soapy=Module(source=receiver),
                     radio_astro=Module(**{name: remember(name) for name in ("ascii_sink", "event_sink", "detect")}),
                     sdrplay3=Module(rsp1a=receiver))
    return {"PyQt5": Module(Qt=qt), "gnuradio": package, "gnuradio.qtgui": Module(Range=Fake, RangeWidget=range_widget),
            "osmosdr": Module(source=receiver), "sip": Module(),
            "bokehgui": Module(textbox=TextBox, radiobutton=WebControl, checkbox=WebControl)}


class Program:
    """One program, started in the present folder."""
    code = {}

    def __init__(self, path):
        self.path, self.boxes, self.used = path, {}, {}
        modules = make_modules(self.boxes, self.used)

        def find(name, globals=None, locals=None, fromlist=(), level=0):
            if name.split(".")[0] in ("PyQt5", "gnuradio", "osmosdr", "bokehgui", "sip"):
                return modules.get(name) or Module()
            return builtins.__import__(name, globals, locals, fromlist, level)

        if path not in self.code:
            self.code[path] = compile(path.read_text(), str(path), "exec")
        names = {"__name__": path.stem, "__builtins__": {**vars(builtins), "__import__": find}}
        exec(self.code[path], names)
        self.program = names[path.stem]()
        self.source = path.read_text()

    def files(self):
        """Return what the blocks write in their files, by the name of the block."""
        found = {}
        for name in FILES:
            if name in self.used:
                self.used[name].obs.write_ascii_file("./", "written.ast")
                found[name] = radio_astro.radioastronomy.Spectrum()
                found[name].read_spec_ast("written.ast")
        return found

    def receiver_gains(self):
        """Return the gains that the receiver was given, in the order of the files."""
        calls = self.used["receiver"].calls
        if "sdrplay3" in self.source:
            attenuation = -calls["set_gainIF"][0]
            first = -calls["set_gainRF"][0] if "set_gainRF" in calls else calls["set_gainLNAstate"][0]
            return [first, attenuation, attenuation]
        if "soapy" in self.source:
            return [calls["set_gain"][1]]
        return [calls[name][0] for name in ("set_gain", "set_if_gain", "set_bb_gain")]


class Programs(unittest.TestCase):
    ARGUMENTS = {"detect": 6, "vmedian": 2}    # C++ blocks have no Python signature

    def setUp(self):
        self.start = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.mkdir(os.path.join(self.folder.name, "nsf"))
        os.chdir(os.path.join(self.folder.name, "nsf"))

    def tearDown(self):
        os.chdir(self.start)
        self.folder.cleanup()

    def prepare(self, path):
        """Write the settings and notes files of one program in the present folder."""
        name = re.search(r'ObsName = ObsName = "(\w+)"', path.read_text())[1]
        for notes in PROGRAMS.glob(name + "*.not"):
            shutil.copy(notes, ".")
        settings = configparser.RawConfigParser()
        settings["main"] = {key: str(value).replace("%", "%%") for key, value in START.items()}
        with open(name + ".conf", "w") as file:
            settings.write(file)

    def compare(self, program, expected):
        """Check the files and the receiver against the settings."""
        for block, header in program.files().items():
            for line in LINES.values():
                self.assertEqual(getattr(header, line), expected[line], f"{program.path.name}: {line} of {block}")
            if block == "ascii_sink" and "T Ave (s)" not in program.boxes:    # there the time sets the number
                self.assertEqual(header.nave, expected["N_Ave."], f"{program.path.name}: number averaged")
            gains = program.receiver_gains()
            self.assertEqual(header.gains[:len(gains)], gains, f"{program.path.name}: gains of {block}")
        for number, name in enumerate(("Gain1", "Gain2", "Gain3")):
            if name in program.boxes:
                self.assertEqual(program.receiver_gains()[number], expected[name], f"{program.path.name}: {name}")
        if "IF_attn" in expected:
            self.assertEqual(program.receiver_gains()[1], expected["IF_attn"], f"{program.path.name}: IF_attn")
        if "detect" in program.used:
            detect = program.used["detect"]
            level = detect.calls["set_dms"][0] if "set_dms" in detect.calls else detect.args[1]
            self.assertEqual(level, expected["N Sigma"], f"{program.path.name}: trigger level")

    def test_programs_use_and_save_the_settings(self):
        self.assertEqual(len(OBSERVING), 35)
        for path in OBSERVING:
            with self.subTest(path.stem), contextlib.redirect_stdout(io.StringIO()):
                self.prepare(path)
                self.use_and_save(path)

    def use_and_save(self, path):
        program = Program(path)
        sdrplay = "sdrplay3" in program.source
        now = {"observer": START["observer"], "site": START["telescope"], "device": START["device"],
               "centerFreqHz": START["frequency"], "bandwidthHz": START["bandwidth"], "telaz": START["azimuth"],
               "telel": START["elevation"], "Gain1": START["gain1"], "Gain2": START["gain2"],
               "Gain3": START["gain3"], "N Sigma": START["nsigma"], "N_Ave.": START["nave"]}
        if sdrplay:
            now["IF_attn"] = START["ifattn"]
        self.compare(program, now)
        if not sdrplay:    # for an SDRplay the name of the device is only a note
            self.assertIn(START["device"], str(program.used["receiver"].args), f"{path.name}: receiver")

        # type in each box
        for label, text in TYPED.items():
            if label in program.boxes:
                program.boxes[label](text)
                value = eng_notation.str_to_num(text) if text[0].isdigit() else text
                now[LINES.get(label, label)] = value
        if "NoGui" not in path.stem and "Web" not in path.stem:
            missing = {"Who", "Tel", "Freq. Hz", "Bandwidth", "Azimuth", "Elevation", "Gain1"} - program.boxes.keys()
            self.assertFalse(missing, path.name)
        self.compare(program, now)

        # start the program again
        self.compare(Program(path), now)

    def test_averaging_time_is_kept(self):
        for name in ("NsfIntegrate60", "NsfWatch60"):
            with self.subTest(name), contextlib.redirect_stdout(io.StringIO()):
                self.prepare(PROGRAMS / (name + ".py"))
                program = Program(PROGRAMS / (name + ".py"))
                program.boxes["T Ave (s)"]("3")
                bandwidth, channels = START["bandwidth"], START["fftsize"]
                for label, text in (("Bandwidth", "2500000"), ("FFT Size", "1024")):
                    program.boxes[label](text)
                    if label == "Bandwidth":
                        bandwidth = float(text)
                    else:
                        channels = int(text)
                    self.assertEqual(program.program.tAve, 3)
                    seconds = program.files()["ascii_sink"].nave * 256 * channels / bandwidth
                    self.assertTrue(3 <= seconds < 3.2, seconds)
                self.assertEqual(Program(program.path).program.tAve, 3)

    def test_programs_with_a_window_wait_at_the_start(self):
        for path in OBSERVING:
            self.prepare(path)
            with contextlib.redirect_stdout(io.StringIO()):
                program = Program(path)
            controls = "NoGui" not in path.stem and path.stem != "NsfWatch80Web"    # these have no control to start with
            for name in ("Record", "EventMode"):
                if hasattr(program.program, name) and isinstance(getattr(program.program, name), (int, bool)):
                    self.assertEqual(bool(getattr(program.program, name)), not controls, f"{path.name}: {name}")

    def test_programs_without_a_window_need_no_keyboard(self):
        programs = sorted(PROGRAMS.glob("*NoGui*.py"))
        self.assertEqual(len(programs), 4)
        for path in programs:
            self.assertNotIn("input(", path.read_text(), path.name)

    def test_programs_call_the_blocks_correctly(self):
        programs = sorted(PROGRAMS.glob("*.py"))
        self.assertEqual(len(programs), 39)
        for path in programs:
            for call in (node for node in ast.walk(ast.parse(path.read_text())) if isinstance(node, ast.Call)):
                function = call.func
                if isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name) \
                        and function.value.id == "radio_astro":
                    block = getattr(radio_astro, function.attr)
                    count = self.ARGUMENTS.get(function.attr) or len(inspect.signature(block.__init__).parameters) - 1
                    self.assertEqual(len(call.args), count, f"{path.name} line {call.lineno}: {function.attr}")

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
            for name in re.findall(r'ObsName = ObsName = "(\w+)"', path.read_text()):
                for suffix in (".conf", ".not"):
                    self.assertTrue((PROGRAMS / (name + suffix)).is_file(), f"{path.name} needs {name}{suffix}")

    def test_notes_files_hold_a_position(self):
        for path in sorted(PROGRAMS.glob("*.not")):
            notes = radio_astro.radioastronomy.Spectrum()
            with contextlib.redirect_stdout(io.StringIO()):
                notes.read_spec_ast(str(path))
            self.assertTrue(notes.tellat and notes.tellon, path.name)

    def test_supplied_settings_name_the_receiver(self):
        for path in sorted(PROGRAMS.glob("Nsf*.py")):
            source = path.read_text()
            name = re.search(r'ObsName = ObsName = "(\w+)"', source)
            if name is None:
                continue
            settings = configparser.ConfigParser()
            settings.read(PROGRAMS / (name[1] + ".conf"))
            default = re.search(r"except: device_save = '([^']*)'", source)[1]
            kind = "SDRPlay" if "sdrplay3" in source else "uri=ip:" if "soapy" in source else "rtl=" if "24" in path.stem else "airspy"
            for device in (settings.get("main", "device", fallback=default), default):
                self.assertTrue(device.startswith(kind), f"{path.name}: {device}")


if __name__ == "__main__":
    unittest.main()
