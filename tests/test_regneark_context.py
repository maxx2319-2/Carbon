import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6.QtWebEngineWidgets")
from PySide6.QtCore import QEventLoop, QTimer, QUrl
from PySide6.QtTest import QTest
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

from path import resource_path

app = QApplication.instance() or QApplication([])

FAKE_BRIDGE = """bridge = {
    reportContext: (l, m) => (window.calls ??= []).push([l, m]),
    run: (id, text) => (window.runs ??= []).push(JSON.parse(text)),
    setStyle() {}, reportMode() {}, reportDirty() {}, reportHistory() {},
    cancel() {}, escape() {}, addWord() {},
}; true"""


def pump(ms=200):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture(scope="module")
def view():
    v = QWebEngineView()
    v.resize(600, 400)
    v.show()
    loop = QEventLoop()
    v.loadFinished.connect(loop.quit)
    v.load(QUrl.fromLocalFile(str(resource_path("Assets_math_live/regneark.html"))))
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    pump(500)
    yield v
    v.close()


def js(view, code):
    out = []
    loop = QEventLoop()
    view.page().runJavaScript(code, 0, lambda r: (out.append(r), loop.quit()))
    QTimer.singleShot(5000, loop.quit)
    loop.exec()
    assert out, "timed out"
    return out[0]


@pytest.fixture(autouse=True)
def fake_bridge(view):
    js(view, FAKE_BRIDGE)
    assert js(view, "typeof bridge.reportContext") == "function"


def sheet(view, rows):
    js(view, f"editor.scrollLeft = 0; setSheet({json.dumps(rows)}); true")
    pump(400)
    reset(view)


def reset(view):
    js(view, "window.calls = []; window.runs = []; true")


def calls(view):
    pump(400)
    return json.loads(js(view, "JSON.stringify(window.calls ?? [])"))


def fields(view):
    return json.loads(js(view, "JSON.stringify([...editor.querySelectorAll('math-field')].map(f => isOut(f) ? 'out' : latexOf(f)))"))


def test_assigning_bridge_from_js_reaches_page_code(view):
    sheet(view, [["code", "1+1"]])
    js(view, "run(); true")
    assert json.loads(js(view, "JSON.stringify(window.runs)")) == [["1+1"]]


def test_context_is_debounced_to_one_call(view):
    sheet(view, [["code", "1"], ["code", "a+b"]])
    js(view, "focusLine(lines()[1]); lines()[1].position = 0; lines()[1].position = 1; lines()[1].position = 2; lines()[1].position = lines()[1].lastOffset; true")
    QTest.keyClicks(view.focusProxy(), "+c")
    got = calls(view)
    latex = js(view, "latexOf(lines()[1])")
    assert latex == "a+b+c"
    assert got == [[latex, "math"]]


def test_context_reports_formula_mode(view):
    sheet(view, [["code", "1"], ["code", "F=m\\cdot a", "formula"]])
    js(view, "focusLine(lines()[1]); true")
    got = calls(view)
    assert js(view, "modeOf(lines()[1])") == "formula"
    assert len(got) == 1
    assert got[0][0].replace(" ", "") == "F=m\\cdota"
    assert got[0][1] == "formula"


def test_context_of_result_row_is_its_owner_line(view):
    sheet(view, [["code", "1"], ["code", "2+3"], ["result", "=5"], ["code", "7"]])
    assert js(view, "isOut(lines()[1].nextElementSibling)")
    js(view, "lines()[1].nextElementSibling.focus(); true")
    got = calls(view)
    assert js(view, "isOut(document.activeElement)")
    assert got == [["2+3", "math"]]


def test_context_of_wrapped_formula_is_the_whole_paragraph(view):
    raw = "a=" + "+".join("b" * 120)
    sheet(view, [["code", "1"], ["code", raw, "formula"]])
    js(view, "reflow(lines()[1]); true")
    pump()
    assert js(view, "lines().length") >= 3
    assert js(view, "lines()[2].dataset.wrap") == "1"
    assert js(view, "paragraphOf(lines()[2]).map(latexOf).reduce(joinLatex)") == raw
    reset(view)
    js(view, "focusLine(lines()[2]); true")
    assert calls(view) == [[raw, "formula"]]


def test_add_line_below_plain_line(view):
    sheet(view, [["code", "a"], ["code", "b"]])
    js(view, "window.A = lines()[0]; window.B = lines()[1]; lastField = A; addLineBelow('x'); true")
    pump()
    assert fields(view) == ["a", "x", "b"]
    assert js(view, "lines()[0] === A && lines()[2] === B")
    assert js(view, "document.activeElement === lines()[1]")
    assert js(view, "modeOf(lines()[1])") == "math"


def test_add_line_below_goes_after_result_row(view):
    sheet(view, [["code", "a"], ["result", "=5"], ["code", "b"]])
    js(view, "lastField = lines()[0]; addLineBelow('x'); true")
    pump()
    assert fields(view) == ["a", "out", "x", "b"]
    assert js(view, "document.activeElement === lines()[1] && isOut(lines()[1].previousElementSibling)")


def test_add_line_below_from_result_row(view):
    sheet(view, [["code", "a"], ["result", "=5"], ["code", "b"]])
    js(view, "lastField = lines()[0].nextElementSibling; addLineBelow('x'); true")
    pump()
    assert fields(view) == ["a", "out", "x", "b"]
    assert js(view, "document.activeElement === lines()[1] && isOut(lines()[1].previousElementSibling)")


def test_add_line_below_runs_and_is_one_undo_step(view):
    sheet(view, [["code", "a"], ["code", "b"]])
    before = js(view, "undoStack.length")
    js(view, "lastField = lines()[0]; addLineBelow('x'); true")
    pump()
    assert json.loads(js(view, "JSON.stringify(window.runs)")) == [["a", "x", "b"]]
    assert js(view, "undoStack.length") == before + 1
    js(view, "undo(); true")
    pump()
    assert fields(view) == ["a", "b"]


def test_replace_line_rewrites_current_line_and_drops_its_result(view):
    sheet(view, [["code", "a"], ["result", "=5"], ["code", "b"]])
    js(view, "window.A = lines()[0]; lastField = A; replaceLine('x'); true")
    pump()
    assert fields(view) == ["x", "b"]
    assert js(view, "lines()[0] === A && document.activeElement === A && lastField === A")
    assert json.loads(js(view, "JSON.stringify(window.runs)")) == [["x", "b"]]


def test_replace_line_from_result_row(view):
    sheet(view, [["code", "a"], ["result", "=5"], ["code", "b"]])
    js(view, "lastField = lines()[0].nextElementSibling; replaceLine('x'); true")
    pump()
    assert fields(view) == ["x", "b"]


def test_replace_line_reports_new_context(view):
    sheet(view, [["code", "a"], ["code", "b"]])
    js(view, "focusLine(lines()[0]); true")
    calls(view)
    reset(view)
    js(view, "replaceLine('x+1'); true")
    assert calls(view) == [["x+1", "math"]]


def test_replace_wrapped_line_replaces_whole_paragraph(view):
    raw = "a=" + "+".join("b" * 120)
    sheet(view, [["code", raw, "formula"], ["code", "c"]])
    js(view, "reflow(lines()[0]); true")
    pump()
    assert js(view, "lines().length") >= 3
    js(view, "lastField = lines()[1]; replaceLine('x'); true")
    pump()
    assert fields(view) == ["x", "c"]


def test_replace_line_is_one_undo_step(view):
    sheet(view, [["code", "a"], ["code", "b"]])
    before = js(view, "undoStack.length")
    js(view, "lastField = lines()[0]; replaceLine('x'); true")
    pump()
    assert js(view, "undoStack.length") == before + 1
    js(view, "undo(); true")
    pump()
    assert fields(view) == ["a", "b"]
