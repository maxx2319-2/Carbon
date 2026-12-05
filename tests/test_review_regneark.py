import io
import json
import os
import signal
import subprocess
import sys
import time
import tokenize
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MPLBACKEND", "agg")

import pytest

pytest.importorskip("PySide6.QtWebEngineWidgets")
from PySide6.QtCore import QCoreApplication, QEventLoop, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtTest import QTest
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])

import gui
import interpreter
from path import resource_path

SRC = Path(__file__).resolve().parent.parent / "src"
ENV = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "MPLBACKEND": "agg"}


def sheet(lines):
    return json.loads(gui._InterpreterBridge.evaluate(None, json.dumps(lines)))


def results(lines):
    return [r[1] for r in sheet(lines) if r[0] in ("result", "error")]


def run_py(code, limit=8):
    try:
        return subprocess.run([sys.executable, "-c", code], cwd=SRC, env=ENV, capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        pytest.fail(f"did not finish within {limit} s")


def timed(body, limit=8):
    proc = run_py("import json, time, quantity\nquantity.CACHE_FILE = quantity.BUNDLED_FILE\nimport gui, interpreter\n" + body, limit)
    return float(proc.stdout.strip().splitlines()[-1])


def pump(ms=200):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def open_view(view=None):
    v = view or QWebEngineView()
    v.resize(900, 700)
    v.show()
    loop = QEventLoop()
    v.loadFinished.connect(loop.quit)
    v.load(QUrl.fromLocalFile(str(resource_path("Assets_math_live/regneark.html"))))
    QTimer.singleShot(15000, loop.quit)
    loop.exec()
    pump(800)
    return v


def js(view, code, timeout=30000):
    out = []
    loop = QEventLoop()
    view.page().runJavaScript(code, 0, lambda r: (out.append(r), loop.quit()))
    QTimer.singleShot(timeout, loop.quit)
    loop.exec()
    if not out:
        raise TimeoutError(code[:80])
    return out[0]


@pytest.fixture
def view():
    v = open_view()
    yield v
    v.close()
    v.deleteLater()
    pump(300)


def test_b01_custom_function_uses_sheet_variables():
    out = results(["g=9.82", "f(x)=g x", "f(2)", "k=2", "q(k)=k^2", "q(3)", "x=5", "h(x)=x^2", "h(2)"])
    assert out[2] == r"\Rightarrow\:\mathrm{19.64}"
    assert out[5] == r"\Rightarrow\:\mathrm{9.0}"
    assert out[8] == r"\Rightarrow\:\mathrm{4.0}"
    assert sheet(["k=2", "q(x)=k x", "Løs(q(x)=6)"])[-2] == ["result", r"\Rightarrow\:\mathrm{3}"]


def test_b02_fraction_unit_with_product_in_denominator():
    out = results([r"1\lbrack\frac{mol}{l\cdot s}\rbrack\cdot2\lbrack s\rbrack", r"8.314\lbrack\frac{J}{mol\cdot K}\rbrack"])
    assert out == [r"\Rightarrow\:\mathrm{2.0\ \frac{mol}{l}}", r"\Rightarrow\:\mathrm{8.314\ \frac{J}{mol\cdot\ K}}"]


def test_b03_digit_after_unit_is_a_power():
    out = results([r"4\lbrack cm3\rbrack", r"\mathrm{EnhedKonvertering}\left(4\lbrack cm3\rbrack,ml\right)"])
    assert out == [r"\Rightarrow\:\mathrm{4.0\ cm^{3}}", r"\Rightarrow\:\mathrm{4\ ml}"]


@pytest.mark.xfail(strict=True, reason="B-04 SystemLøs rejects the Variabler = {x, y} form its help and errors teach")
def test_b04_systemlos_accepts_braces_for_variabler():
    out = results([r"\mathrm{SystemLøs}\left(x+y=10,x-y=2,Variabler=\left\lbrace x,y\right\rbrace\right)"])
    assert out == [r"\Rightarrow\:x = 6,\ y = 4"]


def test_b05_digit_after_exponent_is_not_glued_into_it():
    assert gui.Latex_to_calc(r"2^{3}4") != "2^34"
    assert gui.Latex_to_calc(r"2^{3}\cdot4") == "2^3*4"
    assert gui.Latex_to_calc(r"Fe^{3+}") == "Fe^3+"


@pytest.mark.xfail(strict=True, reason="B-06 Undo after a run restores stale Loop numbers, so the Loop repeats the wrong line")
def test_b06_undo_after_a_run_keeps_loop_on_its_lines(view):
    js(view, r"""(() => { setSheet([["code","x=0"],["code","x=x+1"],["code","y=10"],["code","Loop\\left(2,2,3\\right)"],["code","x"]]);
        showOutput([["code",""],["result","0"],["code",""],["code",""],["result","10"],["code",""],["result","1"],["result","2"],["result","3"],["code",""],["result","3"]], [...editor.children]);
        return true; })()""")
    pump(300)
    for key in "00":
        QTest.keyClicks(view.focusProxy(), key)
        pump(300)
    js(view, "undo(); true")
    pump(300)
    assert js(view, "lines()[3].loop[0] === lines()[1] && lines()[3].loop[1] === lines()[1]")


class FakeBridge(QObject):
    finished = Signal(int, str)

    def __init__(self):
        super().__init__()
        self.dirty = []

    @Slot(result=str)
    def help(self):
        return "{}"

    @Slot(result=str)
    def userWords(self):
        return "[]"

    @Slot(str)
    def reportMode(self, mode):
        pass

    @Slot(bool)
    def reportDirty(self, dirty):
        self.dirty.append(dirty)

    @Slot(int, str)
    def run(self, run_id, data):
        self.finished.emit(run_id, json.dumps([["code", ""], ["result", r"\Rightarrow\:\mathrm{2.0}"]]))


@pytest.mark.xfail(strict=True, reason="B-06 A run changes the saved sheet but does not mark it dirty")
def test_b06_run_marks_the_sheet_dirty():
    v = QWebEngineView()
    bridge = FakeBridge()
    channel = QWebChannel(v.page())
    channel.registerObject("bridge", bridge)
    v.page().setWebChannel(channel)
    open_view(v)
    try:
        js(v, 'setSheet([["code","1+1"]]); true')
        pump(300)
        js(v, "run(); true")
        pump(1000)
        assert js(v, "editor.querySelectorAll('math-field.out').length") == 1
        assert bridge.dirty and bridge.dirty[-1] is True
    finally:
        v.close()
        v.deleteLater()
        pump(300)


@pytest.mark.xfail(strict=True, reason="B-07 A comment on a Loop line makes the loop body run one extra time")
def test_b07_comment_on_loop_line_does_not_add_a_run():
    assert sheet(["y=0", "y+=1", r"Loop(2,2,3)\#tre gange", "y"])[-2] == ["result", r"\Rightarrow\:\mathrm{3.0}"]


@pytest.mark.xfail(strict=True, reason="B-08 Nested loops repeat the wrong lines and can run for hours")
def test_b08_nested_loops_give_no_wrong_values():
    out = results(["x=0", "y=0", "y+=1", "Loop(3,3,2)", "x+=1", "Loop(3,5,2)", "x", "y"])
    assert not any("'" in r for r in out)
    assert out[-2:] == [r"\Rightarrow\:\mathrm{2.0}", r"\Rightarrow\:\mathrm{4.0}"] or any("loop" in r.lower() and "Error" in r for r in out)
    proc = run_py("import interpreter; print(interpreter.EV().ev('a=1\\nLoop(1,1,10000)\\nLoop(1,2,10000)').get(2))")
    assert proc.stdout.strip().startswith("Error")


@pytest.mark.xfail(strict=True, reason="B-09 Simplificer rounds to 2 decimals, so small results become 0.0")
def test_b09_simplificer_keeps_small_values():
    out = results([r"\mathrm{Simplificer}\left(\frac{1}{300}\right)", r"\mathrm{Simplificer}\left(\sqrt{12}+\sqrt{27}\right)"])
    assert out == [r"\Rightarrow\:\mathrm{0.00333333}", r"\Rightarrow\:\mathrm{8.66025}"]


@pytest.mark.xfail(strict=True, reason="B-10 LogistReg always fails, including its own help example")
def test_b10_logistreg_help_example_runs():
    rows = sheet([r"LogistReg(\left\lbrace0,2,4,6,8\right\rbrace,\left\lbrace1,4.5,8.3,9.7,9.96\right\rbrace)"])
    assert [r[0] for r in rows if r[0] != "defs"] == ["code", "image"]


@pytest.mark.xfail(strict=True, reason="B-11 Your own functions don't work in += / -= lines or inside a Loop")
def test_b11_custom_function_in_plus_equals_and_loop():
    rows = sheet(["f(x)=x^2", "a=1", "a+=f(2)", "b=0", "b=b+f(2)", "Loop(5,5,2)", "b"])
    assert not any(r[0] == "error" for r in rows)
    out = [r[1] for r in rows if r[0] == "result"]
    assert out[2] == r"\Rightarrow\:\mathrm{5.0}"
    assert out[-1] == r"\Rightarrow\:\mathrm{8.0}"


@pytest.mark.xfail(strict=True, reason="B-12 Løs rejects a unit value written in scientific notation")
def test_b12_los_accepts_unit_value_in_scientific_notation():
    out = results([r"\mathrm{Løs}\left(x=1.5\cdot10^{-3}\lbrack m\rbrack\right)", r"\mathrm{Løs}\left(x=10^{3}\lbrack m\rbrack\right)", r"\mathrm{Løs}\left(x=100\lbrack m\rbrack/20\lbrack s\rbrack\right)"])
    assert out == [r"\Rightarrow\:\mathrm{0.0015\ m}", r"\Rightarrow\:\mathrm{1000.0\ m}", r"\Rightarrow\:\mathrm{5.0\ \frac{m}{s}}"]


@pytest.mark.xfail(strict=True, reason="B-13 A variable used as an argument loses its significant figures")
def test_b13_variable_argument_keeps_its_significant_figures():
    assert results([r"x=1.234\lbrack m\rbrack", r"\mathrm{EnhedKonvertering}\left(x,cm\right)"])[-1] == r"\Rightarrow\:\mathrm{123.4\ cm}"


@pytest.mark.xfail(strict=True, reason="B-14 A digit typed after a square root moves inside it on screen")
def test_b14_digit_typed_after_square_root_stays_outside_it(view):
    js(view, 'setSheet([["code",""]]); lines()[0].focus(); true')
    pump(300)
    for key in "sqrt2":
        QTest.keyClicks(view.focusProxy(), key)
        pump(100)
    js(view, 'lines()[0].executeCommand("moveToNextChar"); true')
    QTest.keyClicks(view.focusProxy(), "3")
    pump(300)
    assert js(view, "lines()[0].getValue('ascii-math')").replace(" ", "") == "sqrt(2)3"


@pytest.mark.xfail(strict=True, reason="B-14 A loaded \\frac12 shows as 12 over an empty box")
def test_b14_loaded_short_fraction_shows_one_over_two(view):
    js(view, r'setSheet([["code","\\frac12"]]); true')
    pump(300)
    assert js(view, "lines()[0].getValue('ascii-math')") == "(1)/(2)"


@pytest.mark.xfail(strict=True, reason="B-15 Deleting a line while a run is in progress loses the later results")
def test_b15_results_after_a_line_deleted_during_a_run_still_show(view):
    out = js(view, r"""(() => { setSheet([["code","a=1"],["code","b=2"],["code","c=3"],["code","a+b+c"]]);
        bridge = {run() {}, reportMode() {}}; run(); const mf = lines()[2]; mf.focus(); mf.position = 0;
        mf.dispatchEvent(new KeyboardEvent("keydown", {key: "Backspace", bubbles: true, cancelable: true, composed: true}));
        try { showOutput([["code",""],["result","1"],["code",""],["result","2"],["code",""],["result","3"],["code",""],["result","6"]], runLines); }
        catch (e) { return e.message; }
        return [...editor.querySelectorAll("math-field.out")].map(o => o.value).join(); })()""")
    assert out == "1,2,6"


@pytest.mark.xfail(strict=True, reason="B-16 pHTilKoncentration takes its significant figures from the digit count")
def test_b16_ph_decimals_give_concentration_significant_figures():
    out = results([r"\mathrm{pHTilKoncentration}\left(3.5\right)", r"\mathrm{pHTilKoncentration}\left(3.50\right)"])
    assert [out[0], out[2]] == [r"\Rightarrow\:\mathrm{[H_{3}O+]:\ 0.0003\ \frac{mol}{l}}", r"\Rightarrow\:\mathrm{[H_{3}O+]:\ 0.00032\ \frac{mol}{l}}"]


@pytest.mark.xfail(strict=True, reason="B-17 Rounded results lose trailing significant zeros")
def test_b17_rounded_result_keeps_trailing_zeros():
    assert results([r"\mathrm{EnhedKonvertering}\left(1.00\lbrack g\rbrack,kg\right)"]) == [r"\Rightarrow\:\mathrm{0.00100\ kg}"]


@pytest.mark.xfail(strict=True, reason="B-18 Loop deletes the user's own variable i")
def test_b18_loop_keeps_users_own_i():
    assert results(["i=7", "y=0", "y+=i", r"\mathrm{Loop}\left(3,3,2\right)", "i"])[-1] == r"\Rightarrow\:\mathrm{7.0}"


@pytest.mark.xfail(strict=True, reason="B-19 A variable named e breaks scientific notation")
def test_b19_variable_e_does_not_break_scientific_notation():
    assert results(["e=3", "1.5e-3", "e-1"])[1:] == [r"\Rightarrow\:\mathrm{0.0015}", r"\Rightarrow\:\mathrm{2.0}"]


@pytest.mark.xfail(strict=True, reason="B-20 Plot accepts a reversed or empty interval")
def test_b20_plot_rejects_reversed_interval():
    for line in ["Plot(x^2,Interval=(5,-5))", "Plot(x^2,Interval=(3,3))"]:
        out = interpreter.EV().ev(line)[0]
        assert isinstance(out, str) and out.startswith("Error")


@pytest.mark.xfail(strict=True, reason="B-21 Undo after Enter removes the results of every line below")
def test_b21_undo_of_enter_keeps_results_of_lines_below(view):
    js(view, r"""(() => { setSheet([["code","a=1"],["result","\\Rightarrow\\:\\mathrm{1.0}"],["code","b=2"],["result","\\Rightarrow\\:\\mathrm{2.0}"],["code","c=3"],["result","\\Rightarrow\\:\\mathrm{3.0}"]]);
        const mf = lines()[1]; mf.focus(); mf.position = mf.lastOffset;
        mf.dispatchEvent(new KeyboardEvent("keydown", {key: "Enter", bubbles: true, cancelable: true, composed: true})); return true; })()""")
    pump(300)
    js(view, "undo(); true")
    pump(300)
    assert json.loads(js(view, "JSON.stringify(getSheet().map(r => r[1]))")) == ["a=1", r"\Rightarrow\:\mathrm{1.0}", "b=2", "c=3", r"\Rightarrow\:\mathrm{3.0}"]


@pytest.mark.xfail(strict=True, reason="B-22 A malformed Carbon clipboard swallows the paste")
@pytest.mark.parametrize("data", ["not json", "[]", "null"])
def test_b22_malformed_carbon_clipboard_falls_back_to_plain_text(view, data):
    out = js(view, """(() => { setSheet([["code","q"]]); const mf = lines()[0]; mf.focus(); mf.position = mf.lastOffset;
        const dt = new DataTransfer(); dt.setData("text/plain", "a\\nb"); dt.setData("text/html", '<pre data-carbon-lines="%s">a</pre>');
        try { mf.dispatchEvent(new ClipboardEvent("paste", {clipboardData: dt, bubbles: true, cancelable: true, composed: true})); } catch (e) {}
        return JSON.stringify(getSheet().map(r => r[1])); })()""" % data)
    assert out == '["qa","b"]'


@pytest.mark.xfail(strict=True, reason="R-01 String results are formatted as formulas and \\$ keeps its backslash")
def test_r01_string_variable_result_is_shown_as_text():
    rows = sheet([r"a=^{\prime}rapport12\:og\:5^{\prime}", r"Afstem\left(H_2+O_2\to H_2O\right)"])
    assert rows[1] == ["result", r"\Rightarrow\:\text{rapport12 og 5}"]
    assert rows[3] == ["result", r"\Rightarrow\:\mathrm{2H_{2}\ +\ O_{2}\ \to\ \ 2H_{2}O}"]
    assert gui.Latex_to_calc(r"a=^{\prime}pris\:\$5^{\prime}") == "a='pris $5'"


@pytest.mark.xfail(strict=True, reason="S-01 A plot row in a .crbn file can overwrite Math and break the tab")
def test_s01_plot_row_in_a_file_cannot_break_math(view):
    evil = json.dumps({"functions": [{"js": "Math.min--", "label": "x"}], "start": -1, "end": 1})
    js(view, f"setSheet({json.dumps([['code', 'f'], ['plot', evil]])}); true")
    assert js(view, "typeof Math.min") == "function"
    assert js(view, "try { setLine(first, 'x+1', 1); 'ok' } catch (e) { String(e) }") == "ok"


@pytest.mark.xfail(strict=True, reason="C-01 A deeply nested .crbn raises RecursionError instead of the corrupt-file warning")
def test_c01_deeply_nested_regneark_file_is_reported_not_raised(tmp_path, monkeypatch):
    path = tmp_path / "deep.crbn"
    path.write_text('{"rows": ' + "[" * 100000 + "]" * 100000 + "}", encoding="utf-8")
    warnings = []
    monkeypatch.setattr(gui.QMessageBox, "warning", lambda *a: warnings.append(a[1:]))

    class Window:
        def tab_for_path(self, path):
            return -1

        def new_interpreter_tab(self):
            raise AssertionError("a corrupt file should not open a tab")

    gui.MainWindow.load_regneark(Window(), str(path))
    assert len(warnings) == 1


@pytest.mark.xfail(strict=True, reason="C-02 A Loop over a Bjerrum export opens 50 windows")
def test_c02_loop_over_a_bjerrum_export_opens_one_window():
    rows = sheet([r"\mathrm{BjerrumDiagram}\left(4.76,export\right)", r"\mathrm{Loop}\left(1,1,10000\right)"])
    assert sum(r[0] == "bjerrum" for r in rows) == 1


@pytest.mark.xfail(strict=True, reason="C-03 An infinite pKs is exported and raises on the GUI thread")
def test_c03_infinite_pks_gives_an_error_row_not_an_export():
    rows = sheet([r"\mathrm{BjerrumDiagram}\left(1e400,export\right)"])
    assert [r[0] for r in rows] == ["code", "error", "defs"]


@pytest.mark.xfail(strict=True, reason="C-04 A worker that dies mid-run never reports back")
def test_c04_killed_worker_reports_an_error():
    got = []
    bridge = gui._InterpreterBridge()
    bridge.finished.connect(lambda run_id, rows: got.append(run_id))

    def wait_for(cond, limit):
        end = time.time() + limit
        while time.time() < end and not cond():
            QCoreApplication.processEvents()
            time.sleep(0.02)
        return cond()

    try:
        bridge.run(1, json.dumps(["1+1"]))
        assert wait_for(lambda: 1 in got, 5)
        bridge.run(2, json.dumps(["a=1"] + [r"\mathrm{Loop}\left(1,1,10000\right)"] * 40))
        time.sleep(0.3)
        os.kill(bridge.pool._pool[0].pid, signal.SIGKILL)
        assert wait_for(lambda: 2 in got, 2)
    finally:
        bridge.pool.terminate()


@pytest.mark.xfail(strict=True, reason="E-01 Four help examples give errors when typed")
def test_e01_help_examples_run_without_error():
    bad = []
    for key, text in interpreter.EV().help_text.items():
        if key == "Loop" or "Eks: " not in text:
            continue
        example = text.split("Eks: ", 1)[1].strip()
        out = interpreter.EV().ev(example)[0]
        if isinstance(out, str) and out.startswith("Error"):
            bad.append(key)
    assert bad == []


@pytest.mark.xfail(strict=True, reason="E-02 Plot with an empty interval end shows Error: 'PlotF'")
def test_e02_plot_empty_interval_end_gives_usage():
    for line in ["Plot(x,Interval=(,))", "Plot(x,Interval=(1,))"]:
        out = interpreter.EV().ev(line)[0]
        assert "PlotF" not in out
        assert out.startswith("Error: Plot(")


@pytest.mark.xfail(strict=True, reason="E-03 An undefined variable is reported as an unknown unit")
def test_e03_undefined_name_message_mentions_variable():
    assert "variabel" in interpreter.EV().ev("x=y")[0]


@pytest.mark.xfail(strict=True, reason="E-04 Deep nesting gives Python's English recursion error")
def test_e04_deep_nesting_gives_danish_error():
    for latex in ("\\frac{" * 100 + "1" + "}{2}" * 100, "\\left(" * 300 + "1" + "\\right)" * 300, "\\sqrt{" * 300 + "4" + "}" * 300):
        out = json.dumps(sheet([latex]))
        assert "recursion" not in out


@pytest.mark.xfail(strict=True, reason="E-05 Biotek errors have no colon after Error")
def test_e05_biotek_errors_have_colon():
    assert interpreter.EV().ev("DNATilPeptid(AUG)")[0].startswith("Error:")


@pytest.mark.xfail(strict=True, reason="E-06 Messages show Python dicts and the interpreter's rewritten text")
def test_e06_messages_show_what_the_user_typed():
    out = interpreter.EV().ev("3[m]+2[s]")[0]
    assert "{" not in out and "'m'" not in out
    assert "2.0 m" not in interpreter.EV().ev("x=2[m]\n3*x+(")[1]


@pytest.mark.xfail(strict=True, reason="E-07 Usage texts contain English words, a typo and a wrong function name")
def test_e07_usage_texts_are_danish_and_correct():
    texts = interpreter.EV().error_text
    assert "function" not in " ".join(texts.values())
    assert "Bjerrumdiagram(" not in texts["BjerrumDiagram"]
    assert "do kan ikke" not in interpreter.EV().ev("x=0\nLoop(1,1,0)")[1]


@pytest.mark.xfail(strict=True, reason="E-08 The open-file warning is lowercase and says corrupted")
def test_e08_open_warning_is_danish(tmp_path, monkeypatch):
    path = tmp_path / "bad.crbn"
    path.write_text("{}", encoding="utf-8")
    warnings = []
    monkeypatch.setattr(gui.QMessageBox, "warning", lambda *a: warnings.append(a[1:]))

    class Window:
        def tab_for_path(self, path):
            return -1

    gui.MainWindow.load_regneark(Window(), str(path))
    title, text = warnings[0]
    assert title == "Åbn regneark"
    assert "corrupted" not in text and text[0].isupper()


@pytest.mark.xfail(strict=True, reason="P-01 Latex_to_calc takes quadratic time on long runs of spaces")
def test_p01_latex_to_calc_whitespace_is_linear():
    t = timed("t = time.perf_counter()\ngui.Latex_to_calc('a' + ' ' * 60000 + 'b')\nprint(time.perf_counter() - t)\n")
    assert t < 0.5


@pytest.mark.xfail(strict=True, reason="P-02 The first run after a cancel waits about 1.5 s for a new worker")
def test_p02_first_job_after_cancel_is_fast():
    proc = run_py(
        "import time\n"
        "from PySide6.QtCore import QCoreApplication\n"
        "app = QCoreApplication([])\n"
        "import gui\n"
        "b = gui._InterpreterBridge()\n"
        "b.cancel()\n"
        "t = time.perf_counter()\n"
        "b.pool.apply_async(gui._InterpreterBridge.evaluate_in_worker, ('[\"1\"]',)).get(8)\n"
        "print(time.perf_counter() - t)\n"
        "b.pool.terminate()\n"
    )
    assert float(proc.stdout.split()[-1]) < 0.5


@pytest.mark.xfail(strict=True, reason="M-01 Degrees Celsius are not supported and the error names C instead of °C")
def test_m01_unknown_degree_unit_is_named_in_the_error():
    assert results([r"3\lbrack °C\rbrack"]) == [r"\Rightarrow\:\text{Error: ukendt enhed °C}"]


def comments(path, start=1, end=None):
    text = path.read_text(encoding="utf-8")
    return [t.start[0] for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT and start <= t.start[0] <= (end or 10**9)]


@pytest.mark.xfail(strict=True, reason="Q-01 The regneark code has 25 comments, against the CLAUDE.md rule")
def test_q01_no_comments_in_the_regneark_code():
    found = comments(SRC / "gui.py", 805, 1176) + comments(SRC / "interpreter.py") + comments(SRC / "quantity.py") + comments(SRC / "utils.py")
    html = resource_path("Assets_math_live/regneark.html").read_text(encoding="utf-8").splitlines()
    found += [i for i, line in enumerate(html, 1) if line.lstrip().startswith("//")]
    assert found == []


@pytest.mark.xfail(strict=True, reason="Q-02 Dead code and unused imports in the regneark code")
def test_q02_no_dead_code():
    gui_lines = (SRC / "gui.py").read_text(encoding="utf-8").splitlines()
    assert gui_lines[881] != gui_lines[882]
    assert not hasattr(interpreter.EV, "equation_simlify")
    assert not hasattr(interpreter.EV, "unit_bracket_strip")
    for name in ("math", "Figure", "pKb_values", "Path"):
        assert not hasattr(interpreter, name)


def test_stress_5000_plain_lines_through_the_bridge():
    assert timed("lines = [f'{i}+1' for i in range(5000)]\nt = time.perf_counter()\ngui._InterpreterBridge.evaluate(None, json.dumps(lines))\nprint(time.perf_counter() - t)\n") < 2


def test_stress_100000_term_line_evaluates():
    assert timed("t = time.perf_counter()\ninterpreter.EV().ev('1' + '+1' * 100000)\nprint(time.perf_counter() - t)\n") < 3


def test_stress_loop_10000_iterations():
    assert timed("lines = ['x=0', 'x+=1', 'Loop(2,2,10000)']\nt = time.perf_counter()\ngui._InterpreterBridge.evaluate(None, json.dumps(lines))\nprint(time.perf_counter() - t)\n") < 1.5


def test_stress_loop_over_10000_is_refused():
    assert "højst" in interpreter.EV().ev("x=0\nx+=1\nLoop(2,2,100000)")[2]


def test_stress_loop_shows_only_the_last_50_results():
    rows = sheet(["x=0", "x+=1", "Loop(2,2,10000)"])
    assert sum(r[0] == "result" for r in rows) == 1 + 1 + gui.MAX_LOOP_ROWS


def test_stress_500_deep_latex_conversion_is_fast():
    assert timed("t = time.perf_counter()\ngui.Latex_to_calc('\\\\frac{' * 500 + '1' + '}{2}' * 500)\ngui.Latex_to_calc('\\\\sqrt{' * 500 + '4' + '}' * 500)\nprint(time.perf_counter() - t)\n") < 1


def test_stress_20000_line_json_round_trip():
    assert timed("lines = [''] * 10000 + ['1' * 50] * 10000\nt = time.perf_counter()\njson.loads(gui._InterpreterBridge.evaluate(None, json.dumps(lines)))\nprint(time.perf_counter() - t)\n") < 4


def test_stress_5000_term_line_opens(view):
    ms = js(view, """(() => { const t = performance.now(); setSheet([["code", "1+".repeat(5000) + "1"]]); editor.offsetHeight; return performance.now() - t; })()""", 60000)
    assert ms < 3000


def test_stress_300_deep_fraction_opens(view):
    out = js(view, """(() => { try { const t = performance.now(); setSheet([["code", "\\\\frac{".repeat(300) + "1" + "}{2}".repeat(300)]]); editor.offsetHeight; return performance.now() - t; } catch (e) { return "threw " + e.name; } })()""", 60000)
    assert not isinstance(out, str) and out < 2000


def test_stress_getsheet_on_300_lines_is_fast(view):
    js(view, """(() => { const rows = []; for (let i = 0; i < 300; i++) rows.push(["code", "x_{" + i + "}=" + i]); setSheet(rows); return true; })()""", 60000)
    assert js(view, "(() => { const t = performance.now(); JSON.stringify(getSheet()); return performance.now() - t; })()") < 100


def test_stress_100000_char_text_line_opens(view):
    ms = js(view, """(() => { const t = performance.now(); setSheet([["code", "\\\\mathrm{" + "a".repeat(100000) + "}"]]); editor.offsetHeight; return performance.now() - t; })()""", 60000)
    assert ms < 5000
