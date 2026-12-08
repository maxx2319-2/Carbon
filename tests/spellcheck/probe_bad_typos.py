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

TYPOS = ["desvere", "nødvndig", "eksprimnet", "raektoin", "foraeldre", "hetrozygot", "kosentration", "fotsyntse", "tempertaur", "simpeltn", "konklussion", "recesiv", "homozygod", "molekyle", "eksperimentt"]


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
    gui._settings = QSettings(os.path.join(tempfile.mkdtemp(), "t.ini"), QSettings.IniFormat)

    view = QWebEngineView()
    channel = QWebChannel(view.page())
    bridge = gui._InterpreterBridge(view)
    channel.registerObject("bridge", bridge)
    view.page().setWebChannel(channel)
    loop = QEventLoop()
    view.loadFinished.connect(loop.quit)
    view.load(QUrl.fromLocalFile(os.path.abspath(os.path.join(ROOT, "Assets_math_live", "regneark.html"))))
    loop.exec()
    for _ in range(200):
        if js(view, "spell.ready && bridge !== null"):
            break
        wait(50)

    code = """(() => {
        const typos = %s, out = [];
        const edits1 = w => { const r = new Set(); for (let i = 0; i < w.length - 1; i++) r.add(spellSwap(w, i)); for (let i = 0; i < w.length; i++) r.add(w.slice(0, i) + w.slice(i + 1)); for (let i = 0; i < w.length; i++) for (const c of SPELL_LETTERS) r.add(w.slice(0, i) + c + w.slice(i + 1)); for (let i = 0; i <= w.length; i++) for (const c of SPELL_LETTERS) r.add(w.slice(0, i) + c + w.slice(i)); return r; };
        for (const t of typos) {
            let t0 = performance.now();
            const now = spellSuggest(t);
            const tNow = performance.now() - t0;
            t0 = performance.now();
            const found = new Map();
            let checks = 0;
            for (const a of edits1(t)) for (const b of edits1(a)) { if (found.has(b)) continue; checks++; if (spell.da.check(b)) found.set(b, spellDistance(t, b)); }
            const tTwo = performance.now() - t0;
            out.push({typo: t, now, nowMs: Math.round(tNow), two: [...found].sort((x, y) => x[1] - y[1]).slice(0, 5).map(x => x[0]), twoMs: Math.round(tTwo), checks});
        }
        return JSON.stringify(out);
    })()""" % json.dumps(TYPOS)
    for row in json.loads(js(view, code)):
        print(f"{row['typo']:14} now={row['now']!s:45} ({row['nowMs']}ms) | 2-edit={row['two']!s:55} ({row['twoMs']}ms, {row['checks']} checks)")

    view.close()
    app.quit()
    os._exit(0)


if __name__ == "__main__":
    main()
