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

EXTRA = ["Eksprimnet", "kemmi", "natriumklorid", "fotosyntesse", "glukoze"]

PATCH = r"""
spellSuggest = function (word, limit = 5) {
    const lower = word.toLowerCase(), seen = new Set([lower]), ranked = [];
    const add = c => {
        if (seen.has(c)) return;
        seen.add(c);
        if (spellTSpelling(c)) return;
        const rank = spellChemical(c) && spellPlausible(c) ? -4 : spellInDict(c) ? 0 : spellSafeCompound(c, lower) ? 10 : null;
        if (rank !== null) ranked.push([c, rank + spellDistance(lower, c)]);
    };
    for (let i = 0; i < lower.length - 1; i++) add(spellSwap(lower, i));
    for (let i = 0; i < lower.length; i++) add(lower.slice(0, i) + lower.slice(i + 1));
    for (let i = 0; i < lower.length; i++) for (const c of SPELL_LETTERS) add(lower.slice(0, i) + c + lower.slice(i + 1));
    for (let i = 0; i <= lower.length; i++) for (const c of SPELL_LETTERS) add(lower.slice(0, i) + c + lower.slice(i));
    if (lower.length >= 6 && !ranked.some(([, r]) => r < 10))
        ranked.push(...spellChemFuzzy(lower).filter(c => !seen.has(c) && !spellTSpelling(c) && (spellInDict(c) || spellPlausible(c))).map(c => [c, 4 + spellDistance(lower, c) - (spellInDict(c) ? 0.5 : 0)]).sort((a, b) => a[1] - b[1]).slice(0, 3));
    if (!ranked.some(([, r]) => r < 10)) {
        for (const c of spell.da.suggestFromReplacements(lower) ?? []) add(c);
        for (const w of spell.da.dictionaryTable.keys()) if (w[0] === lower[0] && Math.abs(w.length - lower.length) <= 2 && spellDistance(lower, w) <= 2) add(w);
    }
    ranked.sort((a, b) => a[1] - b[1]);
    const direct = ranked.filter(([, r]) => r < 10);
    return (direct.length ? direct : ranked.slice(0, 3)).slice(0, limit).map(([c]) => spellCase(word, c));
}; true
"""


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
    words = [t for t in TYPOS if t != "molekyle"] + EXTRA
    run = """JSON.stringify(%s.map(t => { const t0 = performance.now(); const s = spellSuggest(t); return [t, s, Math.round(performance.now() - t0)]; }))""" % json.dumps(words)
    before = json.loads(js(view, run))
    js(view, PATCH)
    after = json.loads(js(view, run))
    for (t, b, bms), (_, a, ams) in zip(before, after):
        print(f"{t:14} before={b!s:48} after={a!s:60} real={bms}ms")
    view.close()
    app.quit()
    os._exit(0)


if __name__ == "__main__":
    main()
