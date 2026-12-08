import json
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

from PySide6.QtCore import QEventLoop, QSettings, QTimer, QUrl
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
    for _ in range(200):
        if js(view, "spell.ready && bridge !== null"):
            break
        wait(50)

    report = """(() => {
        const b = window.B, host = b.getBoundingClientRect();
        const sq = [...b.shadowRoot.querySelectorAll('.spell > div')].map(d => d.style.top);
        return JSON.stringify({hostTop: Math.round(host.top), hostHeight: Math.round(host.height), squiggleTops: sq});
    })()"""

    js(view, """(() => {
        applyMode(first, 'text');
        setLine(first, '\\\\text{en helt almindelig linje}');
        window.A2 = newLine(first, '\\\\text{endnu en linje}', 'text', first.style.fontSize);
        window.B = newLine(A2, '\\\\text{her er flubbergast forkert}', 'text', first.style.fontSize);
        lines().forEach(spellSchedule);
        return true;
    })()""")
    wait(400)
    print("before:", js(view, report))

    js(view, "A2.remove(); lines().forEach(spellSchedule); true")
    wait(400)
    print("after line above removed:", js(view, report))

    view.close()
    app.quit()
    os._exit(0)


if __name__ == "__main__":
    main()
