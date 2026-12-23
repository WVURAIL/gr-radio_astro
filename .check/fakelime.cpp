// Stand-in for the LimeSuite Soapy driver on a LimeSDR Mini, with the same limits and errors.
#include <SoapySDR/Device.hpp>
#include <SoapySDR/Registry.hpp>
#include <chrono>
#include <cmath>
#include <complex>
#include <cstdio>
#include <map>
#include <random>
#include <stdexcept>
#include <thread>
using namespace SoapySDR;
typedef std::chrono::steady_clock Clock;
struct FakeLime : Device {
  double rate = 0, freq = 0, total = 32, tia = 0, pga = 0, phase = 0; long long n = 0, sent = 0; Clock::time_point t0;
  std::string ant = "LNAW"; std::mt19937 rng{1}; std::vector<float> noise;
  FakeLime() { std::normal_distribution<float> d; noise.resize(1 << 20); for (auto &x : noise) x = d(rng); }
  std::string getDriverKey() const { return "FT601"; }
  size_t getNumChannels(const int) const { return 1; }
  std::vector<std::string> getStreamFormats(const int, const size_t) const { return {"CF32", "CS12", "CS16"}; }
  std::string getNativeStreamFormat(const int, const size_t, double &fs) const { fs = 2048; return "CS16"; }
  Stream *setupStream(const int, const std::string &f, const std::vector<size_t> &c, const Kwargs &) {
    if (c.size() > 1 || (c.size() && c[0] > 0)) throw std::runtime_error("only one channel");
    if (f != "CF32") throw std::runtime_error("format " + f); return (Stream *)this; }
  void closeStream(Stream *) {}
  size_t getStreamMTU(Stream *) const { return 1020; }
  int activateStream(Stream *, const int, const long long, const size_t) { t0 = Clock::now(); sent = 0; fprintf(stderr, "FAKE stream on rate=%.0f freq=%.0f gain=%.0f tia=%.0f pga=%.0f ant=%s\n", rate, freq, total, tia, pga, ant.c_str()); return 0; }
  int deactivateStream(Stream *, const int, const long long) { return 0; }
  int readStream(Stream *, void *const *b, const size_t num, int &flags, long long &ts, const long) {
    if (rate <= 0) return SOAPY_SDR_STREAM_ERROR;
    size_t m = std::min<size_t>(num, 8192); auto *o = (std::complex<float> *)b[0];
    auto due = t0 + std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double>((sent + m) / rate));
    std::this_thread::sleep_until(due); if (Clock::now() - due > std::chrono::seconds(2)) { t0 = Clock::now(); sent = 0; }
    const double step = 2 * M_PI * (1420.9e6 - freq) / rate; const float s = 0.02f; size_t k = rng() % (noise.size() - 2 * m);
    for (size_t i = 0; i < m; i++) { phase += step; std::complex<float> x(s * noise[k + 2 * i], s * noise[k + 2 * i + 1]); x += std::polar(0.01f, (float)phase);
      if ((n + (long long)i) % (long long)(3 * rate) == (long long)rate) x += std::complex<float>(0.8f, 0.3f); o[i] = x; }
    phase = std::fmod(phase, 2 * M_PI); n += m; sent += m; flags = 0; ts = 0; return (int)m; }
  std::vector<std::string> listAntennas(const int, const size_t) const { return {"NONE", "LNAH", "LNAL_NC", "LNAW", "Auto"}; }
  void setAntenna(const int, const size_t, const std::string &a) { for (auto &x : listAntennas(1, 0)) if (x == a) { ant = a; return; } throw std::runtime_error("SoapyLMS7::setAntenna(RX, " + a + ") - unknown antenna name"); }
  std::string getAntenna(const int, const size_t) const { return ant; }
  bool hasDCOffsetMode(const int d, const size_t) const { return d == SOAPY_SDR_RX; }
  void setDCOffsetMode(const int, const size_t, const bool) {}
  std::vector<std::string> listGains(const int, const size_t) const { return {"TIA", "LNA", "PGA"}; }
  void setGain(const int, const size_t, const double v) { total = std::max(-12.0, std::min(61.0, v)); fprintf(stderr, "FAKE gain %.0f\n", total); }
  void setGain(const int, const size_t, const std::string &g, const double v) { fprintf(stderr, "FAKE gain %s %.0f\n", g.c_str(), v); if (g == "TIA") tia = v; else if (g == "PGA") pga = v; }
  double getGain(const int, const size_t) const { return total; }
  double getGain(const int, const size_t, const std::string &g) const { return g == "TIA" ? tia : g == "PGA" ? pga : 27; }
  Range getGainRange(const int, const size_t) const { return Range(-12, 61); }
  Range getGainRange(const int, const size_t, const std::string &g) const { return g == "TIA" ? Range(0, 12) : g == "PGA" ? Range(-12, 19) : Range(0, 30); }
  void setFrequency(const int, const size_t, const std::string &c, const double f, const Kwargs &) { if (c == "RF") { if (f < 10e6 || f > 3.5e9) throw std::runtime_error("SoapyLMS7::setFrequency() failed"); freq = f; } }
  double getFrequency(const int, const size_t, const std::string &c) const { return c == "RF" ? freq : 0; }
  std::vector<std::string> listFrequencies(const int, const size_t) const { return {"RF", "BB"}; }
  RangeList getFrequencyRange(const int, const size_t, const std::string &) const { return {Range(10e6, 3.5e9)}; }
  void setSampleRate(const int, const size_t, const double r) { if (r < 100e3 || r > 30.72e6) throw std::runtime_error("SoapyLMS7::setSampleRate() failed"); rate = r; }
  double getSampleRate(const int, const size_t) const { return rate; }
  RangeList getSampleRateRange(const int, const size_t) const { return {Range(100e3, 30.72e6)}; }
  void setBandwidth(const int, const size_t, const double b) { fprintf(stderr, "FAKE filter %.0f%s\n", b, (b < 1.4001e6 || b > 130e6) ? " OUT OF RANGE" : ""); }
  double getBandwidth(const int, const size_t) const { return rate; }
  RangeList getBandwidthRange(const int, const size_t) const { return {Range(1.4001e6, 130e6)}; }
  bool hasHardwareTime(const std::string &w) const { return w.empty(); }
  void setHardwareTime(const long long, const std::string &w) {
    if (!w.empty()) throw std::invalid_argument("SoapyLMS7::setHardwareTime(" + w + ") unknown argument");
    if (rate == 0) throw std::runtime_error("SoapyLMS7::setHardwareTime() sample rate unset"); }
};
static KwargsList find(const Kwargs &) { Kwargs k; k["label"] = "fake LimeSDR Mini"; return {k}; }
static Device *make(const Kwargs &) { return new FakeLime(); }
static Registry reg("lime", &find, &make, SOAPY_SDR_ABI_VERSION);
