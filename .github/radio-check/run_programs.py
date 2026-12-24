#!/usr/bin/env python3
"""Run the telescope programs with a simulated receiver, and check the files that they save.

    xvfb-run -a python3 .github/radio-check/run_programs.py [--jobs 4] [program ...]

README.md in this folder says what to install first. For each program this script

1. copies examples/nsf to a new folder and chooses the simulated receiver in the settings,
2. starts the program, types new values in its window and records (one_program.py),
3. stops it as Ctrl+C does,
4. compares the saved files with the signal that simulated_receiver.cpp makes.
"""
import argparse
import concurrent.futures
import configparser
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

import numpy as np
from gnuradio.radio_astro import radioastronomy

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1] / 'examples' / 'nsf'
OBSERVER, TELESCOPE = 'Ada Lovelace', 'School horn'
LINE_HZ, PULSE_SECONDS = 1420.9e6, 2.7    # as in simulated_receiver.cpp
RUN_SECONDS, STOP_SECONDS = 22, 20
# Programs that also run with an FFT size of 4096
LONG_FFT = ('NsfIntegrate60', 'NsfIntegrate100', 'NsfDetect60', 'NsfWatch60', 'NsfWatch100', 'NsfWatchNoGui60')


def programs():
    """The programs for receivers that osmosdr supports. The others need their own driver."""
    return [p.stem for p in sorted(EXAMPLES.glob('Nsf*.py')) if 'osmosdr.source(' in p.read_text()]


def build_receiver(folder):
    subprocess.run(['g++', '-shared', '-fPIC', '-O2', '-std=c++14', str(HERE / 'simulated_receiver.cpp'),
                    '-o', f'{folder}/libsimulated.so', '-lSoapySDR'], check=True)
    os.environ['SOAPY_SDR_PLUGIN_PATH'] = str(folder)


def change_settings(folder, fft):
    for path in folder.glob('*.conf'):
        settings = configparser.ConfigParser()
        settings.read(path)
        if not settings.has_section('main'):
            continue
        settings['main'].update(device='soapy=0,driver=simulated', nave='20', nsigma='5.0',
                                gain1='21.0', gain2='0.0', gain3='0.0')
        if fft:
            settings['main'].update(fftsize=str(fft), samplesize=str(fft))
        with path.open('w') as f:
            settings.write(f)


def read(path):
    spectrum = radioastronomy.Spectrum()
    spectrum.read_spec_ast(str(path))
    return spectrum


def check_header(spectrum, bandwidth, frequency):
    """What was typed in the window must be in the file."""
    found = (spectrum.observer.strip(), spectrum.site.strip(), spectrum.bandwidthHz, spectrum.centerFreqHz)
    typed = (OBSERVER, TELESCOPE, bandwidth, frequency)
    return [f'the file has {a!r} instead of {b!r}' for a, b in zip(found, typed) if a != b]


def check_spectra(files, bandwidth, frequency, late):
    s = read(files[-1])
    problems = check_header(s, bandwidth, frequency)
    channel = s.bandwidthHz / s.nChan
    offset = (np.arange(s.nChan) - s.nChan / 2) * channel
    outside = np.abs(offset) > 3 * channel    # leaves out the receiver's own signal at the center
    peak = s.centerFreqHz + offset[outside][np.argmax(np.array(s.ydataA[:s.nChan])[outside])]
    if abs(LINE_HZ - s.centerFreqHz) < s.bandwidthHz / 2 and abs(peak - LINE_HZ) > 2 * channel:
        problems.append(f'the line is at {peak / 1e6:.4f} MHz instead of {LINE_HZ / 1e6:.4f}')
    expected = s.nave * s.nmedian / channel
    if not late and abs(s.durationSec - expected) > 0.05 + 0.02 * expected:
        problems.append(f'the average covers {s.durationSec:.2f} s instead of {expected:.2f}')
    return problems


def check_events(files, bandwidth, frequency, late):
    problems, times = [], []
    for path in files:
        s = read(path)
        if path != files[0]:    # the first event can come before the new values
            problems += check_header(s, bandwidth, frequency)
        size = np.hypot(s.ydataA, s.ydataB)
        if abs(size[len(size) // 2] - s.epeak) > 2e-4 * s.epeak + 1e-6:
            problems.append(f'{path.name} has the peak of another event')
        times.append(s.emjd * 86400)
    gaps = np.diff(times)
    wrong = np.abs(gaps - PULSE_SECONDS * np.round(gaps / PULSE_SECONDS))
    # A busy computer can delay one event, so the typical gap has the narrow limit.
    if not late and len(gaps) and (np.median(wrong) > 0.005 or wrong.max() > 0.25):
        problems.append(f'the times between events are {1000 * np.median(wrong):.1f} ms off, '
                        f'and {1000 * wrong.max():.1f} ms at worst')
    return problems


def run(name, fft=None):
    with tempfile.TemporaryDirectory() as top:
        folder = Path(top) / 'nsf'
        shutil.copytree(EXAMPLES, folder)
        change_settings(folder, fft)
        text = (folder / f'{name}.py').read_text()
        settings = re.search(r'ObsName = ObsName = "(\w+)"', text).group(1) + '.conf'
        with (folder / 'log').open('w') as log:
            # The programs without a window stop when their input ends, so keep it open.
            program = subprocess.Popen([sys.executable, '-u', str(HERE / 'one_program.py'), name, OBSERVER, TELESCOPE],
                                       cwd=folder, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT)
            problems = []
            try:
                program.wait(RUN_SECONDS)
                problems.append('it ended by itself')
            except subprocess.TimeoutExpired:
                program.send_signal(signal.SIGINT)
                try:
                    program.wait(STOP_SECONDS)
                except subprocess.TimeoutExpired:
                    program.kill()
                    program.wait()
                    problems.append('it did not stop')
            program.stdin.close()
        log = (folder / 'log').read_text()
        problems += re.findall(r'(?m)^\w*Error\b.*', log)[-1:]
        if 'SIMULATED start' not in log:
            problems.append('it did not use the receiver')
        late = 'SIMULATED late' in log

        conf = configparser.ConfigParser()
        conf.read(folder / settings)
        bandwidth = float(conf['main'].get('bandwidth', '2.4e6'))    # NsfDetect24 has no such setting at first
        frequency = float(conf['main']['frequency'])
        spectra = sorted(Path(top).glob('data/*.ast')) + sorted(Path(top).glob('data/*.hot'))
        events = sorted(Path(top).glob('events/*.eve'))
        if 'Detect' not in name and not spectra:
            problems.append('it saved no spectra')
        if 'Integrate' not in name and not events:
            problems.append('it saved no events')
        if spectra:
            problems += check_spectra(spectra, bandwidth, frequency, late)
        if events:
            problems += check_events(events, bandwidth, frequency, late)
    title = name + (f' with an FFT size of {fft}' if fft else '')
    line = f'{title}: {len(spectra)} spectra, {len(events)} events'
    if late:
        line += ', times not checked because this computer was too slow'
    return line, problems, log, late


def run_and_report(job, again=False):
    try:
        line, problems, log, late = run(*job)
    except Exception as error:    # for example a file that can't be read
        line, problems, log, late = job[0], [f'the check stopped: {error!r}'], '', False
    if again and late and not problems:
        problems.append('it failed the first time, and this time the computer was too slow to check the times')
    report = [('FAILED  ' if problems else 'ok      ') + line]
    if problems:
        report += ['        ' + p for p in problems] + ['        The last lines it printed:']
        report += ['        | ' + l for l in log.strip().splitlines()[-12:]]
    print('\n'.join(report), flush=True)
    return not problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 1) // 4),
                        help='how many programs run at the same time (default: one for every four processor cores)')
    parser.add_argument('program', nargs='*', help='such as NsfIntegrate60 (default: all that can run)')
    options = parser.parse_args()
    names = options.program or programs()
    work = [(name, None) for name in names] + [(name, 4096) for name in names if name in LONG_FFT]
    started = time.time()
    with tempfile.TemporaryDirectory() as folder:
        build_receiver(folder)
        with concurrent.futures.ThreadPoolExecutor(options.jobs) as pool:
            failed = [job for job, right in zip(work, pool.map(run_and_report, work)) if not right]
        if failed:
            print('Again, one at a time, because a busy computer can disturb the times:', flush=True)
            failed = [job for job in failed if not run_and_report(job, again=True)]
    print(f'{len(work) - len(failed)} of {len(work)} runs are right, after {time.time() - started:.0f} seconds')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
