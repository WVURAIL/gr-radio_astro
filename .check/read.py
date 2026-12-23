import glob, sys, configparser, numpy as np
from gnuradio.lightwork import radioastronomy as ra
name, conf = sys.argv[1], sys.argv[2]
c = configparser.ConfigParser(); c.read(conf); bw = float(c["main"].get("bandwidth", "2.4e6")); fr = float(c["main"].get("frequency", "1420.4e6"))
a = sorted(glob.glob("../data/*.ast") + glob.glob("../data/*.hot")); e = sorted(glob.glob("../events/*.eve")); out = []
if a:
    s = ra.Spectrum(); s.read_spec_ast(a[-1]); y = np.array(s.ydataA[:s.nChan]); f = s.centerFreqHz - s.bandwidthHz / 2 + np.arange(s.nChan) * s.bandwidthHz / s.nChan
    mid = np.abs(f - s.centerFreqHz) > 3 * s.bandwidthHz / s.nChan
    pk = f[mid][np.argmax(y[mid])]; tone = abs(1420.9e6 - s.centerFreqHz) < s.bandwidthHz / 2; exp = s.nave * s.nmedian * s.nChan / s.bandwidthHz
    who = s.observer.strip() == "Ada Lovelace" and s.site.strip() == "School horn"
    ok = who and s.bandwidthHz == bw and s.centerFreqHz == fr and (not tone or abs(pk - 1420.9e6) <= 2 * s.bandwidthHz / s.nChan)
    out.append(f"spectra={len(a)} bw={s.bandwidthHz/1e6:g} f={s.centerFreqHz/1e6:g} chan={s.nChan} peak={pk/1e6:.4f} time={s.durationSec:.2f}/{exp:.2f} {'OK' if ok else 'BAD (conf bw %g f %g)' % (bw, fr)}")
if e:
    own = 0; ok = True; when = []
    for name_ in e:
        s = ra.Spectrum(); s.read_spec_ast(name_); m = np.hypot(s.ydataA, s.ydataB); own += abs(m[len(m) // 2] - s.epeak) < 2e-4 * s.epeak + 1e-6
        if name_ != e[0]: ok &= s.bandwidthHz == bw and s.centerFreqHz == fr and s.observer.strip() == "Ada Lovelace" and s.site.strip() == "School horn"    # the first can come before the change
        when.append(s.emjd * 86400.)
    gap = np.diff(when); off = 1000 * np.abs(gap - 3 * np.round(gap / 3)) if len(when) > 1 else [0.]
    out.append(f"events={len(e)} spacing off by up to {max(off):.2f} ms, own peak in {own} bw={s.bandwidthHz/1e6:g} f={s.centerFreqHz/1e6:g} n={s.nSamples} {'OK' if ok and own == len(e) else 'BAD (conf bw %g f %g)' % (bw, fr)}")
print("RUN", name, " | ".join(out) or "no files", "| conf f=%g" % (fr / 1e6), "| signed", repr(s.observer.strip()), "at", repr(s.site.strip())) if out else print("RUN", name, "no files")
