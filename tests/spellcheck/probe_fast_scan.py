import json
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe_bad_typos import ROOT, TYPOS, js, wait

from PySide6.QtCore import QEventLoop, QSettings, QUrl
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

sys.path.insert(0, os.path.join(ROOT, "src"))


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
        const out = [];
        for (const t of %s) {
            const t0 = performance.now();
            const rep = spell.da.suggestFromReplacements(t) ?? [];
            const t1 = performance.now();
            const hits = [];
            for (const w of spell.da.dictionaryTable.keys()) if (w[0] === t[0] && Math.abs(w.length - t.length) <= 2) { const d = spellDistance(t, w); if (d <= 2) hits.push([w, d]); }
            hits.sort((a, b) => a[1] - b[1]);
            out.push({t, repMs: +(t1 - t0).toFixed(1), rep, scanMs: Math.round(performance.now() - t1), hits: hits.slice(0, 5).map(h => h[0] + ':' + h[1].toFixed(1))});
        }
        return JSON.stringify(out);
    })()""" % json.dumps(TYPOS)
    for row in json.loads(js(view, code)):
        print(f"{row['t']:14} rep={row['rep']!s:14} ({row['repMs']}ms)  scan {row['scanMs']:4}ms {row['hits']}")
    view.close()
    app.quit()
    os._exit(0)


if __name__ == "__main__":
    main()
