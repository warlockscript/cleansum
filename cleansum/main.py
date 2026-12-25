"""Starts the window."""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QStandardPaths, Qt, QTimer, QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance, qmlRegisterType

from . import APP, AUTHOR, __version__
from .planner import Planner
from .plots import Plot

HERE = Path(__file__).resolve().parent


class FileOpener(QObject):
    """macOS hands over a double-clicked plan as an event, not on the command line."""

    def __init__(self, planner, app):
        super().__init__(app)
        self.planner = planner
        app.installEventFilter(self)

    def eventFilter(self, _target, e):
        if e.type() == QEvent.Type.FileOpen and e.file():
            self.planner.open(e.file())
            return True
        return False


def main(argv=None):
    args = list(sys.argv if argv is None else argv)
    if "--version" in args:
        print(APP, __version__)
        return 0
    # one look everywhere, and the only control style the packages carry
    os.environ["QT_QUICK_CONTROLS_STYLE"] = "Basic"
    app = QGuiApplication(args)
    app.setApplicationName(APP)
    app.setApplicationVersion(__version__)
    app.setOrganizationName(AUTHOR)
    app.setDesktopFileName("cleansum")
    app.setWindowIcon(QIcon(str(HERE / "icon.png")))
    # CLEANSUM_SHOTS=folder: take a picture of every page and quit (release check)
    shots = os.environ.get("CLEANSUM_SHOTS")
    folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
    planner = Planner(None if shots else Path(folder) / APP)
    Plot.planner = planner
    FileOpener(planner, app)
    qmlRegisterSingletonInstance(Planner, "CleanSum", 1, 0, "Planner", planner)
    qmlRegisterType(Plot, "CleanSum", 1, 0, "Plot")
    engine = QQmlApplicationEngine()
    engine.addImageProvider("field", planner.field)
    problems = []
    engine.warnings.connect(lambda ws: problems.extend(w.toString() for w in ws))
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    files = [a for a in app.arguments()[1:] if not a.startswith("-") and Path(a).is_file()]
    if files:
        planner.open(files[0])
    if shots:
        from .shots import Shots
        run = Shots(planner, engine.rootObjects()[0], Path(shots), problems)
        QTimer.singleShot(1200, run.next)
    code = app.exec()
    planner.close()
    del engine
    return code
