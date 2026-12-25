# Third-party notices

The CleanSum packages include these works. Their licence texts are in the `licenses` folder
of the installed app and in `packaging/licenses` in the source.

| Work | Licence | Source code |
|---|---|---|
| Qt 6.12.1 | LGPL 3 | https://download.qt.io/official_releases/qt/ |
| PySide6 and Shiboken6 6.12.1 | LGPL 3 | https://download.qt.io/official_releases/QtForPython/ |
| Python | PSF License | https://www.python.org/downloads/source/ |
| NumPy 2.4.4, with OpenBLAS and LAPACK | BSD 3-Clause, and those listed in `NumPy.txt` | https://github.com/numpy/numpy |
| PyInstaller start-up program | GPL 2 with an exception that allows any use | https://github.com/pyinstaller/pyinstaller |

Qt and PySide6 are used unmodified, as separate library files. You may replace them with your
own builds: they are in the `_internal/PySide6` and `_internal/shiboken6` folders of the installed app.

Qt itself includes other works, listed at https://doc.qt.io/qt-6/licenses-used-in-qt.html

## Microphone data

Names and brands belong to their owners. Figures in `cleansum/mics.json` are facts copied from
the page linked in each entry. No maker has endorsed CleanSum.
