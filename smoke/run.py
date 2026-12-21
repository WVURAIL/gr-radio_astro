# Load one generated flowgraph with the radio hardware replaced by a fake source, run it for two seconds, report.
import importlib
import importlib.util
import inspect
import os
import sys
import tempfile
import time
import traceback
import types

f = os.path.abspath(sys.argv[1])
os.environ["QT_QPA_PLATFORM"] = "offscreen"
h = tempfile.mkdtemp()
os.environ["HOME"] = h
os.environ["XDG_RUNTIME_DIR"] = h
os.makedirs(h + "/.gnuradio", exist_ok=True)
os.makedirs(h + "/a/b/c")
os.chdir(h + "/a/b/c")
sys.argv = [f]

from gnuradio import blocks, gr  # noqa: E402

src = open(f).read()


def fake(name, n_in, n_out, size):
    """Return a constructor for a stand-in block that accepts any arguments and any set_ or get_ call."""
    def make(*a, **k):
        class Block(gr.hier_block2):
            def __init__(self):
                gr.hier_block2.__init__(self, name, gr.io_signature(n_in, max(n_in, 1) if n_in else 0, size),
                                        gr.io_signature(n_out, n_out, size))
                if n_out:
                    self.a = blocks.null_source(size)
                    self.b = blocks.throttle(size, 1e6)
                    self.connect(self.a, self.b, self)
                else:
                    self.a = blocks.null_sink(size)
                    self.connect(self, self.a)
        b = Block()
        for w in set(w for w in dir_names(src) if w.startswith(("set_", "get_"))):
            if not hasattr(b, w):
                setattr(b, w, lambda *a, **k: 0)
        return b
    return make


def dir_names(s):
    import re
    return re.findall(r"\.(\w+)\(", s)


source = fake("fake source", 0, 1, gr.sizeof_gr_complex)


class TimeSpec:
    def __init__(self, *a, **k):
        pass


def stub(name, **kw):
    m = types.ModuleType(name)
    m.__dict__.update(kw)

    def get(n):
        if "source" in n or n.startswith("rsp"):
            return source
        raise AttributeError(n)
    m.__getattr__ = get
    sys.modules[name] = m
    if name.startswith("gnuradio."):
        setattr(sys.modules["gnuradio"], name.split(".")[1], m)




def logged(label, real, n_in, n_out, size):
    """A stand-in for a radio that accepts only the methods of the real block, and prints every setting."""
    allowed = set(dir(real))

    def make(*a, **k):
        print("SIM", label, "made with", *a, flush=True)
        b = fake(label, n_in, n_out, size)()
        for w in dir_names(src):
            if w.startswith("set_") and w in vars(b):
                delattr(b, w)
        for w in allowed:
            if w == "calibrate" or w.startswith("set_") and "affinity" not in w and "buffer" not in w:
                setattr(b, w, lambda *x, _w=w, **y: print("SIM", label, _w, *x, flush=True))
        return b
    return make


from gnuradio import audio, iio  # noqa: E402
import limesdr  # noqa: E402
iio.get_pluto_uri = lambda: "ip:found"
iio.fmcomms2_source_fc32 = logged("pluto", iio.fmcomms2_source_fc32, 0, 1, gr.sizeof_gr_complex)
limesdr.source = logged("limesdr", limesdr.source, 0, 1, gr.sizeof_gr_complex)
audio.sink = logged("audio sink", audio.sink, 1, 0, gr.sizeof_float)
audio.source = logged("audio source", audio.source, 0, 1, gr.sizeof_float)
from gnuradio import dspira  # noqa: E402
import gnuradio  # noqa: E402
sys.modules["gnuradio.radio_astro"] = gnuradio.radio_astro = dspira
import osmosdr  # noqa: E402  (the real driver, reading a file instead of a radio)
import numpy as np  # noqa: E402
(np.random.normal(size=400000).astype(np.float32) * 0.05).tofile(h + "/iq.c64")
real_source = osmosdr.source


class LoggedSource(gr.hier_block2):
    """The real gr-osmosdr source on a file, printing every setting it is given."""
    def __init__(self, args=""):
        gr.hier_block2.__init__(self, "osmosdr", gr.io_signature(0, 0, 0), gr.io_signature(1, 1, gr.sizeof_gr_complex))
        print("SIM osmosdr args", args)
        self.real = real_source(args="numchan=1 file=%s/iq.c64,freq=1420e6,rate=1e6,repeat=true,throttle=true" % h)
        self.connect(self.real, self)
        for n in dir(self.real):
            if n.startswith("set_") and n not in dir(gr.hier_block2) and "processor_affinity" not in n:
                setattr(self, n, self.logged(n))

    def logged(self, n):
        def call(*a, **k):
            print("SIM osmosdr", n, *[x if isinstance(x, (int, float, str)) else type(x).__name__ for x in a], flush=True)
            return getattr(self.real, n)(*a, **k)
        return call


osmosdr.source = LoggedSource
blocks.file_source = lambda size, *a: fake("fake file", 0, 1, size)()      # the recordings are not in the repository

try:
    qt = "Qt.QWidget" in src
    if qt:
        from PyQt5 import Qt
        app = Qt.QApplication(sys.argv)
    sp = importlib.util.spec_from_file_location("flow", f)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    C = [c for c in vars(m).values() if inspect.isclass(c) and issubclass(c, gr.top_block)
         and c is not gr.top_block and c.__module__ == "flow"]
    tb = C[0]()
    tb.start()
    t = time.time()
    while time.time() - t < 2.0:
        if qt:
            app.processEvents()
        time.sleep(0.02)
    for n in sorted(x[4:] for x in vars(C[0]) if x.startswith("get_")):
        print("VAR", n, repr(getattr(tb, "get_" + n)()))
    bad = []
    pressed = 0
    rsp = getattr(tb, "sdrplay3_rsp1a_0", None)
    if rsp is not None:
        print("SET start", rsp.s, rsp.errors)
        want = dict(Frequency=("freq", 1.3e9), Bandwidth=("rate", 6e6), IF_attn=("ifgr", 41.0), Gain1=("lna", 3.0), IQMode=("iq", None), DebugOn=("debug", None),
                    DcOffsetMode=("dc", None), DabNotch=("dabnotch", None), BroadcastNotch=("rfnotch", None), BiasOn=("biasT", None))
        for n, (key, new) in want.items():
            old = getattr(tb, "get_" + n)()
            if bool(new is None and rsp.s[key] != bool(old)) or (new is not None and key != "lna" and rsp.s[key] != old):
                bad.append("start %s: %r not %r" % (n, rsp.s[key], old))
            v = new if new is not None else (not bool(old))
            getattr(tb, "set_" + n)(v)
            if key != "lna" and rsp.s[key] != v or (key == "lna" and "legacy" in os.environ.get("KIND", "") and rsp.s[key] != v):
                bad.append("change %s: %r not %r" % (n, rsp.s[key], v))
            getattr(tb, "set_" + n)(old)
        print("SET end", rsp.s, rsp.errors, flush=True)
        bad += rsp.errors
    for n, v in (("Attn1", 60), ("Gain1", 55.0), ("Gain2", 11.0), ("Gain3", 9.0), ("Frequency", 1419e6), ("FreqMHz", 1401), ("OffsetMHz", 0.2), ("Bandwidth", 3e6)):
        if hasattr(tb, "set_" + n) and rsp is None:
            old = getattr(tb, "get_" + n)()
            print("SIM ---- %s %r -> %r" % (n, old, v), flush=True)
            getattr(tb, "set_" + n)(v)
            print("SIM ---- %s back" % n, flush=True)
            getattr(tb, "set_" + n)(old)

    def press(name, fn, *a):
        global pressed
        pressed += 1
        print("PRESS", name, flush=True)
        try:
            fn(*a)
        except Exception as e:
            x = [y for y in traceback.extract_tb(e.__traceback__) if y.filename == f]
            bad.append("%s: %s %s @%s" % (name, type(e).__name__, str(e).splitlines()[0][:90], x[-1].lineno if x else "?"))
    for n in sorted(vars(C[0])):
        if n.startswith("set_") and hasattr(tb, "get_" + n[4:]):
            press(n, getattr(tb, n), getattr(tb, "get_" + n[4:])())
    if qt:
        sys.excepthook = lambda t, v, k: bad.append("control: %s %s @%s" % (t.__name__, str(v)[:90], [y.lineno for y in traceback.extract_tb(k) if y.filename == f][-1:]))
        def ours(w):                     # leave out the plots' own pop-up settings windows
            p = w
            while p is not None and p is not tb:
                if p.metaObject().className().endswith("DisplayForm") or isinstance(p, Qt.QDialog):
                    return False
                p = p.parent()
            return True
        app.processEvents()
        for w in filter(ours, tb.findChildren(Qt.QLineEdit)):
            if w.objectName() != "qt_spinbox_lineedit":
                press("text box", (w.editingFinished if "_line_edit.editingFinished" in src else w.returnPressed).emit)
        for w in filter(ours, tb.findChildren(Qt.QComboBox)):
            press("menu", w.currentIndexChanged[int].emit, w.currentIndex())
        for w in filter(ours, tb.findChildren(Qt.QPushButton)):
            press("button", w.click)
        app.processEvents()
    # change the vector length while the program runs, and record every window sent to a block
    class Recorder:
        def __init__(self, block):
            self.block, self.sent = block, []

        def set_k(self, k):
            self.sent.append(np.array(k))
            if len(k) == length:             # a wrong length would make the block read past its window
                self.block.set_k(k)
    length = tb.get_vec_length()
    rec = {}
    for n, b in list(vars(tb).items()):
        if "multiply_const" in n:
            rec[n] = (Recorder(b), np.array(b.k()))
            setattr(tb, n, rec[n][0])
    for new in (length, length // 2, length * 2):
        for r, k in rec.values():
            r.sent.clear()
        try:
            tb.set_vec_length(new)
            what = "accepted"
        except Exception as e:
            what = "%s: %s" % (type(e).__name__, str(e)[:70])
        wrong = sum(len(k) != length for r, _ in rec.values() for k in r.sent)
        same = all(r.sent and np.allclose(r.sent[-1], k, rtol=1e-5, atol=1e-6) for r, k in rec.values()) if new == length else None
        print("LEN %d -> %d %s | windows sent %d, wrong length %d, last ones match the start %s"
              % (length, new, what, sum(len(r.sent) for r, _ in rec.values()), wrong, same), flush=True)
    tb.stop()
    tb.wait()
    res = "RUNS, %d controls pressed" % pressed + ("" if not bad else ", %d FAIL: " % len(bad) + "; ".join(bad)[:330])
except BaseException as e:
    tr = [x for x in traceback.extract_tb(e.__traceback__) if x.filename == f]
    msg = (str(e).strip().splitlines() or [""])[0][:170]
    res = "FAILS %s: %s @ line %s: %s" % (type(e).__name__, msg, tr[-1].lineno if tr else "?", (tr[-1].line or "")[:130] if tr else "")
print("\nRESULT|" + res, flush=True)
sys.stdout.flush()
tb = None
import gc  # noqa: E402
gc.collect()
os._exit(0)
