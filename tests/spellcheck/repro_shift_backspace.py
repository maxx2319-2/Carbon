import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

from PySide6.QtCore import QEventLoop, QSettings, QTimer, QUrl, Qt
from PySide6.QtTest import QTest
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def js(view, code):
    loop, out = QEventLoop(), []
    view.page().runJavaScript(code, 0, lambda r: (out.append(r), loop.quit()))
    loop.exec()
    return out[0]


def main():
    app = QApplication(sys.argv)
    import gui
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"

    ini = os.path.join(tempfile.mkdtemp(), "carbon_test.ini")
    gui._settings = QSettings(ini, QSettings.IniFormat)

    view = QWebEngineView()
    view.resize(900, 700)
    channel = QWebChannel(view.page())
    bridge = gui._InterpreterBridge(view)
    channel.registerObject("bridge", bridge)
    view.page().setWebChannel(channel)
    loop = QEventLoop()
    view.loadFinished.connect(loop.quit)
    view.load(QUrl.fromLocalFile(os.path.abspath(os.path.join(ROOT, "Assets_math_live", "regneark.html"))))
    loop.exec()
    view.show()
    view.activateWindow()
    view.setFocus()
    for _ in range(200):
        if js(view, "spell.ready && bridge !== null"):
            break
        wait(50)

    for mode, raw in [("text", "\\\\text{abcdef}"), ("math", "abcdef")]:
        js(view, f"applyMode(first, '{mode}'); setLine(first, '{raw}'); first.focus(); first.position = 3; true")
        wait(200)
        target = view.focusProxy() or view
        QTest.keyClick(target, Qt.Key_Backspace, Qt.ShiftModifier)
        wait(200)
        print(f"{mode}: shift+Backspace at 'abc|def' ->", js(view, "first.getValue('ascii-math') + '  caret=' + first.position"))

    view.close()
    app.quit()
    os._exit(0)


if __name__ == "__main__":
    main()
