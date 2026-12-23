import configparser, glob, os
for f in glob.glob("*.conf"):
    c = configparser.ConfigParser(); c.read(f)
    if not c.has_section("main"): continue
    m = c["main"]; m["device"] = "soapy=0,driver=lime"; m["gain1"] = "21.0"; m["gain2"] = "0.0"; m["gain3"] = "0.0"; m["nave"] = "20"
    for k in ("nsigma", "nsimga"): m[k] = "5.0"
    if os.environ.get("FFT"): m["fftsize"] = m["samplesize"] = os.environ["FFT"]
    c.write(open(f, "w"))
