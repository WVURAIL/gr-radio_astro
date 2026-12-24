// A receiver that exists only in software, for run_programs.py. SoapySDR loads it as "driver=simulated".
//
// It has the limits of a LimeSDR Mini and delivers its samples at the real speed:
// noise, a spectral line at 1420.9 MHz, and a pulse of one sample every 2.7 seconds.
#include <SoapySDR/Device.hpp>
#include <SoapySDR/Registry.hpp>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <complex>
#include <cstdio>
#include <random>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

typedef std::chrono::steady_clock Clock;

const double LINE_HZ = 1420.9e6;
const double PULSE_SECONDS = 2.7;    // not a whole number, so that a time cut to whole seconds shows

class SimulatedReceiver : public SoapySDR::Device
{
    double d_rate = 0, d_frequency = 0, d_gain = 32, d_phase = 0;
    long long d_made = 0;    // samples since the program started
    long long d_sent = 0;    // samples since d_start
    Clock::time_point d_start;
    std::string d_antenna = "LNAW";
    std::mt19937 d_random{ 1 };
    std::vector<float> d_noise;

public:
    SimulatedReceiver() : d_noise(1 << 20)
    {
        std::normal_distribution<float> normal;
        for (float& x : d_noise)
            x = normal(d_random);
    }

    std::string getDriverKey() const { return "simulated"; }
    size_t getNumChannels(const int) const { return 1; }

    // Samples
    std::vector<std::string> getStreamFormats(const int, const size_t) const { return { "CF32" }; }
    std::string getNativeStreamFormat(const int, const size_t, double& full_scale) const
    {
        full_scale = 1;
        return "CF32";
    }
    SoapySDR::Stream* setupStream(const int,
                                  const std::string& format,
                                  const std::vector<size_t>& channels,
                                  const SoapySDR::Kwargs&)
    {
        if (format != "CF32" || channels.size() > 1 || (channels.size() == 1 && channels[0] != 0))
            throw std::runtime_error("the simulated receiver has one channel of CF32 samples");
        return reinterpret_cast<SoapySDR::Stream*>(this);
    }
    void closeStream(SoapySDR::Stream*) {}
    size_t getStreamMTU(SoapySDR::Stream*) const { return 1020; }
    int activateStream(SoapySDR::Stream*, const int, const long long, const size_t)
    {
        d_start = Clock::now();
        d_sent = 0;
        fprintf(stderr, "SIMULATED start\n");
        return 0;
    }
    int deactivateStream(SoapySDR::Stream*, const int, const long long) { return 0; }

    int readStream(SoapySDR::Stream*,
                   void* const* buffers,
                   const size_t wanted,
                   int& flags,
                   long long& time,
                   const long)
    {
        if (d_rate <= 0)
            return SOAPY_SDR_STREAM_ERROR;
        const size_t count = std::min<size_t>(wanted, 8192);

        // Wait until a real receiver would have these samples.
        const std::chrono::duration<double> duration((d_sent + count) / d_rate);
        const auto due = d_start + std::chrono::duration_cast<Clock::duration>(duration);
        std::this_thread::sleep_until(due);
        if (Clock::now() - due > std::chrono::milliseconds(100))
            fprintf(stderr, "SIMULATED late\n"); // the computer is too slow
        if (Clock::now() - due > std::chrono::seconds(2)) {
            d_start = Clock::now();
            d_sent = 0;
        }

        auto* out = static_cast<std::complex<float>*>(buffers[0]);
        const double step = 2 * M_PI * (LINE_HZ - d_frequency) / d_rate;
        const long long period = std::llround(PULSE_SECONDS * d_rate);
        size_t k = d_random() % (d_noise.size() - 2 * count);
        for (size_t i = 0; i < count; i++, k += 2) {
            d_phase += step;
            out[i] = 0.02f * std::complex<float>(d_noise[k], d_noise[k + 1]) +
                     std::polar(0.01f, static_cast<float>(d_phase));
            if ((d_made + static_cast<long long>(i)) % period == static_cast<long long>(d_rate))
                out[i] += std::complex<float>(0.8f, 0.3f);
        }
        d_phase = std::fmod(d_phase, 2 * M_PI);
        d_made += count;
        d_sent += count;
        flags = 0;
        time = 0;
        return static_cast<int>(count);
    }

    // Settings, with the limits of a LimeSDR Mini
    std::vector<std::string> listAntennas(const int, const size_t) const
    {
        return { "NONE", "LNAH", "LNAL_NC", "LNAW", "Auto" };
    }
    void setAntenna(const int, const size_t, const std::string& name)
    {
        for (const auto& known : listAntennas(SOAPY_SDR_RX, 0))
            if (name == known) {
                d_antenna = name;
                return;
            }
        throw std::runtime_error("unknown antenna " + name);
    }
    std::string getAntenna(const int, const size_t) const { return d_antenna; }

    std::vector<std::string> listGains(const int, const size_t) const { return { "TIA", "LNA", "PGA" }; }
    void setGain(const int, const size_t, const double value)
    {
        d_gain = std::max(-12.0, std::min(61.0, value));
    }
    void setGain(const int, const size_t, const std::string&, const double) {}
    double getGain(const int, const size_t) const { return d_gain; }
    double getGain(const int, const size_t, const std::string&) const { return 0; }
    SoapySDR::Range getGainRange(const int, const size_t) const { return { -12, 61 }; }
    SoapySDR::Range getGainRange(const int, const size_t, const std::string&) const { return { -12, 30 }; }

    std::vector<std::string> listFrequencies(const int, const size_t) const { return { "RF", "BB" }; }
    void setFrequency(const int,
                      const size_t,
                      const std::string& name,
                      const double value,
                      const SoapySDR::Kwargs&)
    {
        if (name != "RF")
            return;
        if (value < 10e6 || value > 3.5e9)
            throw std::runtime_error("frequency out of range");
        d_frequency = value;
    }
    double getFrequency(const int, const size_t, const std::string& name) const
    {
        return name == "RF" ? d_frequency : 0;
    }
    SoapySDR::RangeList getFrequencyRange(const int, const size_t, const std::string&) const
    {
        return { SoapySDR::Range(10e6, 3.5e9) };
    }

    void setSampleRate(const int, const size_t, const double value)
    {
        if (value < 100e3 || value > 30.72e6)
            throw std::runtime_error("sample rate out of range");
        d_rate = value;
    }
    double getSampleRate(const int, const size_t) const { return d_rate; }
    SoapySDR::RangeList getSampleRateRange(const int, const size_t) const
    {
        return { SoapySDR::Range(100e3, 30.72e6) };
    }
    void setBandwidth(const int, const size_t, const double) {}
    double getBandwidth(const int, const size_t) const { return d_rate; }
    SoapySDR::RangeList getBandwidthRange(const int, const size_t) const
    {
        return { SoapySDR::Range(1.4001e6, 130e6) };
    }

    bool hasDCOffsetMode(const int direction, const size_t) const { return direction == SOAPY_SDR_RX; }
    void setDCOffsetMode(const int, const size_t, const bool) {}
    bool hasHardwareTime(const std::string& what) const { return what.empty(); }
    void setHardwareTime(const long long, const std::string& what)
    {
        if (!what.empty())
            throw std::invalid_argument("unknown clock " + what);
        if (d_rate == 0)
            throw std::runtime_error("set the sample rate first");
    }
};

static SoapySDR::KwargsList find(const SoapySDR::Kwargs&)
{
    SoapySDR::Kwargs found;
    found["label"] = "simulated receiver";
    return { found };
}
static SoapySDR::Device* make(const SoapySDR::Kwargs&) { return new SimulatedReceiver(); }
static SoapySDR::Registry registration("simulated", &find, &make, SOAPY_SDR_ABI_VERSION);
