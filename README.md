# CleanSum

Mic coverage, phase and feedback planner for live sound, by **Master Pro Sounds and Lights Services**, Cebu City.

- **Choir mics:** see where mics cancel each other as moving waves, drawn to scale on a 1 m grid. Compare 12 mics with one
  per section, place mics on stands or hanging, set their height, shade the gain, and listen to the result.
  Switch to a quartet, trio, duet or solo, and drag singers to where they really stand.
- **Wireless and wedges:** see why many open mics make a tuned wedge feed back, and which mics use up the margin.
- **Export** a report as PDF or HTML: the map, the checks, and every mic's place and settings.
- **Why it cancels:** two mics, one voice, and the arithmetic.
- **Microphone list:** 218 models from 23 brands with published figures and a link to each source, checked against
  the makers' own pages, manuals and spec sheets.

It is free, needs no licence key, and works without internet.

![Choir page](website/img/choir.webp)

## What the results mean

Each mic is an ideal capsule of its published pattern type. Makers publish measured polar plots as pictures, not data, so two
supercardioids from different brands calculate the same; their sensitivity does differ and sets the preamp note. Use the
results to compare layouts, then confirm by ear or with a measurement. The app explains the model under
"How this is calculated".

## Run it from source

Python 3.11 or newer.

```
python -m pip install -r requirements.txt
python -m cleansum
```

## Build it

Every script makes its own environment with pinned libraries, runs the tests, builds, then starts the built app and opens
every page. It stops if any of that fails. Results go to `installer-output`.

### Windows 10 or 11, 64-bit

Install [Python](https://www.python.org/downloads/) and, for the installer, [Inno Setup 6](https://jrsoftware.org/isdl.php).

```
build_release.bat              the app, in dist\CleanSum
build_release.bat installer    also CleanSum-Setup-<version>.exe
```

The installer is not signed, so Windows SmartScreen may warn the first time it runs.

### Linux, 64-bit

```
sudo apt install python3-venv dpkg-dev rpm xvfb          # Debian, Ubuntu
sudo dnf install python3 dpkg rpm-build xorg-x11-server-Xvfb   # Fedora

scripts/build_linux.sh            # the app, in dist-linux/CleanSum
scripts/build_linux.sh package    # also a .deb and a .rpm
```

Packages work on systems whose glibc is as new as the build machine's. Built on Ubuntu 24.04 they need glibc 2.39: Ubuntu
24.04, Debian 13, Fedora 40, or newer. Build on an older system to support older ones.

```
sudo apt install ./installer-output/cleansum_0.1.4_amd64.deb
sudo dnf install ./installer-output/cleansum-0.1.4-1.x86_64.rpm
```

### macOS

Run this on a Mac, with Python from python.org or Homebrew. **This script has not been run yet:** it was written without a Mac.

```
scripts/build_macos.sh        # CleanSum.app, for this Mac's processor
scripts/build_macos.sh dmg    # also a .dmg
```

The app is signed for the Mac that built it. To give it to other people without a warning, set `SIGN_ID` to your Apple
Developer ID and notarize the `.dmg`; the script's first lines say how.

## Where things are

| | |
|---|---|
| `cleansum/engine.py` | the acoustics, with no user interface |
| `cleansum/advice.py` | turns results into the sentences and checks on screen |
| `cleansum/planner.py` | the plan being edited, undo, files; what QML talks to |
| `cleansum/export.py` | the PDF and HTML report |
| `cleansum/plots.py`, `cleansum/shaders` | maps, charts and the moving waves |
| `cleansum/qml` | the interface |
| `cleansum/mics.json` | the microphone list |
| `tests` | `python -m unittest discover -s tests` |
| `website` | the web page |

To change a version, edit `cleansum/__init__.py`. After editing a `.frag` file, compile it again with Qt's `qsb`:
`qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o x.frag.qsb x.frag`.

To correct a microphone, edit its entry in `mics.json` and keep `source` pointing at the page with the figure. Leave a figure
`null` if the maker does not state it.

## Licence

Copyright © 2026 Master Pro Sounds and Lights Services.

CleanSum is free software under the [GNU General Public License, version 3](LICENSE). You may use, share and change it. If you
distribute it, changed or not, pass on the source under the same licence and keep this notice. It comes with no warranty.

The libraries it uses are listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
