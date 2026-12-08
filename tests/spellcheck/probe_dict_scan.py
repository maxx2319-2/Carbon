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
    print("dictionaryTable words:", js(view, "spell.da.dictionaryTable.size"))
    print("has inflected forms:", js(view, "['eksperimentet','molekyler','koncentrationen'].map(w => spell.da.dictionaryTable.has(w))"))
    code = """(() => {
        let t0 = performance.now();
        const byLen = [];
        for (const w of spell.da.dictionaryTable.keys()) if (/^[\p{Ll}]+$/u.test(w)) (byLen[w.length] ??= []).push(w);
        const build = Math.round(performance.now() - t0);
        const out = [];
        for (const t of %s) {
            t0 = performance.now();
            const hits = [];
            for (let n = t.length - 2; n <= t.length + 2; n++) for (const w of byLen[n] ?? []) { const d = spellDistance(t, w); if (d <= 2) hits.push([w, d]); }
            hits.sort((a, b) => a[1] - b[1]);
            out.push({t, ms: Math.round(performance.now() - t0), hits: hits.slice(0, 5).map(h => h[0] + ':' + h[1].toFixed(1))});
        }
        const typo = [];
        for (const t of %s) { t0 = performance.now(); const s = spell.da.suggest(t); typo.push({t, ms: Math.round(performance.now() - t0), s}); }
        return JSON.stringify({build, out, typo});
    })()""" % (json.dumps(TYPOS), json.dumps(TYPOS))
    r = json.loads(js(view, code))
    print("bucket build ms:", r["build"])
    for row in r["out"]:
        print(f"{row['t']:14} {row['ms']:5}ms {row['hits']}")
    print("--- typo.js suggest ---")
    for row in r["typo"]:
        print(f"{row['t']:14} {row['ms']:5}ms {row['s']}")
    view.close()
    app.quit()
    os._exit(0)


if __name__ == "__main__":
    main()
