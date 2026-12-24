# Check the telescope programs without a radio

`run_programs.py` starts the telescope programs with a simulated receiver. It types new values in their windows, records, stops them, and checks the files that they saved.
Use it after you change a block or a program, and when a new version of Ubuntu or GNU Radio comes out.

It runs the programs that read the receiver through `osmosdr`, such as those for the Airspy and the RTL-SDR. The programs for the PlutoSDR and the SDRplay need other drivers, so it leaves them out.
It can't show that a program works with a real receiver.

## On GitHub

Push your version to a branch called `radio-check`:

```sh
git push --force origin HEAD:radio-check
```

[Actions](https://github.com/WVURAIL/gr-radio_astro/actions) then shows a run called "Radio check", with one job for each Ubuntu version. It takes about 20 minutes. Delete the branch afterwards:

```sh
git push origin --delete radio-check
```

## On your computer

[Install gr-radio_astro](../../docs/installation.md) with your change first. Then:

```sh
sudo apt-get install libsoapysdr-dev xvfb
xvfb-run -a python3 .github/radio-check/run_programs.py
```

Add the name of a program, such as `NsfIntegrate60`, to run only that one.

## What it checks

- The program starts, and stops with Ctrl+C.
- The frequency, bandwidth, observer and telescope in the files are the ones in the window.
- The spectral line is at the right frequency, and the average covers the right time.
- Each event has its own peak, and the times between events are right.

On a slow computer the simulated receiver falls behind. The result then says that the times were not checked.

| File | What it does |
| --- | --- |
| [run_programs.py](run_programs.py) | Runs the programs and checks their files |
| [one_program.py](one_program.py) | Starts one program and uses it as an observer would |
| [simulated_receiver.cpp](simulated_receiver.cpp) | The simulated receiver, with the limits of a LimeSDR Mini |
