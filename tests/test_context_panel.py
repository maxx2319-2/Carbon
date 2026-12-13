import json
import re

import pytest
from PySide6.QtWidgets import QInputDialog, QPushButton

from test_stress_window import gui, isolated_settings, js, ready, settle, wait_for, window


def button(panel, text):
    return next(b for b in panel.findChildren(QPushButton) if b.text() == text and not b.isHidden() and not b.parentWidget().isHidden())


def shown(panel):
    return [k for k, s in panel.sections.items() if not s.isHidden()]


def shows_hint(panel):
    return not panel.hint.isHidden() and not shown(panel)


def shows_equation(panel):
    return panel.hint.isHidden() and "ligning" in shown(panel)


def clean(latex):
    return re.sub(r"\\textcolor\{[^}]*\}|\s", "", latex or "")


def answers(monkeypatch, *values):
    queue = list(values)
    take = lambda *a, **k: (queue.pop(0), True) if queue else ("", False)
    for name in ("getText", "getItem", "getDouble", "getInt"):
        monkeypatch.setattr(QInputDialog, name, staticmethod(take))


def click(panel, latex, text, *values, monkeypatch, mode="math"):
    got = []
    panel.inserted.connect(lambda l: got.append(("add", l)))
    panel.replaced.connect(lambda l: got.append(("edit", l)))
    panel.show_context(latex, mode)
    answers(monkeypatch, *values)
    button(panel, text).click()
    return got


def evaluate(*lines):
    rows = json.loads(gui._InterpreterBridge.evaluate(None, json.dumps(list(lines))))
    return [r for r in rows if r[0] not in ("code", "defs")]


@pytest.mark.parametrize("latex, sections", [
    (r"5\left\lbrack km\right\rbrack\cdot3", ["tal"]),
    ("x^2+3x", ["udtryk", "tal"]),
    ("x^2+3x=5", ["ligning"]),
    (r"v=5\left\lbrack\frac{m}{s}\right\rbrack", ["ligning", "tal"]),
    (r"f\left(x\right)=x^2", ["funktion"]),
    (r"Plot\left(x^2\right)", ["plot"]),
    (r"Løs\left(x^2=4\right)", ["løs"]),
    (r"ExpReg\left(\left\lbrace0,1\right\rbrace,\:\left\lbrace2,6\right\rbrace\right)", ["regression"]),
    (r"Afstem\left(H_2+O_2\to H_2O\right)", ["afstem"]),
    (r"BjerrumDiagram\left(2.15,\:7.2\right)", ["bjerrum"]),
    (r"PHBeregning\left(4.76,\:0.10\right)", []),
    ("x^2+ +", []),
    (r"123\sqrt{\placeholder{}}", []),
])
def test_sections(latex, sections):
    panel = gui.ContextPanel()
    panel.show_context(r"F=m\cdot a", "formula")
    panel.show_context(latex, "math")
    assert shown(panel) == sections
    assert panel.hint.isHidden() == bool(sections)


def test_text_and_empty_lines_show_placement_hint():
    panel = gui.ContextPanel()
    for latex, mode in (("hej med dig", "text"), ("", "math")):
        panel.show_context(r"F=m\cdot a", "formula")
        panel.show_context(latex, mode)
        assert shows_hint(panel), (latex, mode)
        assert panel.hint.text() == "Placér markøren i en matematiklinje"


def test_lines_without_tools_say_so():
    panel = gui.ContextPanel()
    panel.show_context(r"PHBeregning\left(4.76,\:0.10\right)", "math")
    assert shows_hint(panel)
    assert panel.hint.text() == "Ingen værktøjer til denne linje"


def test_formula_equation_letters():
    panel = gui.ContextPanel()
    panel.show_context(r"F=m\cdot a", "formula")
    assert shows_equation(panel)
    assert panel.letters == ["F", "a", "m"]


def test_assignment_uses_all_letters():
    panel = gui.ContextPanel()
    panel.show_context("x=51y+z", "math")
    assert shown(panel) == ["ligning", "tal"]
    assert panel.letters == ["x", "y", "z"]


def test_second_equation_replaces_letters():
    panel = gui.ContextPanel()
    panel.show_context(r"F=m\cdot a", "formula")
    panel.show_context(r"y=k\cdot x", "formula")
    assert panel.letters == ["k", "x", "y"]
    panel.show_context(r"F=m\cdot a", "formula")
    assert panel.letters == ["F", "a", "m"]


def test_plot_buttons_only_for_x():
    panel = gui.ContextPanel()
    panel.show_context("t^2", "math")
    assert panel.plot.isHidden()
    panel.show_context("x^2", "math")
    assert not panel.plot.isHidden()


def test_solve_buttons_match_function():
    panel = gui.ContextPanel()
    visible = lambda: [b.text() for b in (panel.change_variable, panel.change_interval, panel.change_guess) if not b.isHidden()]
    panel.show_context(r"Løs\left(x^2=4\right)", "math")
    assert visible() == ["Ændr variabel", "Ændr interval"]
    panel.show_context(r"NumeriskLøs\left(x^2=4\right)", "math")
    assert visible() == ["Ændr variabel", "Ændr startgæt"]
    panel.show_context(r"SystemLøs\left(x+y=1,\:x-y=0\right)", "math")
    assert visible() == ["Ændr interval", "Ændr startgæt"]


CASES = [
    (r"2.345\cdot3", "Afrund", [1], "add", r"Round\left(2.345\cdot3,\:1\right)"),
    (r"5\left\lbrack km\right\rbrack\cdot3", "Konvertér", ["m"], "add", r"EnhedKonvertering\left(5\left\lbrack km\right\rbrack\cdot3,\:m\right)"),
    (r"5\left\lbrack km\right\rbrack\cdot3", "SI", [], "add", r"EnhedKonvertering\left(5\left\lbrack km\right\rbrack\cdot3,\:SI\right)"),
    (r"\sqrt{12}", "Simplificér", [], "add", r"Simplificer\left(\sqrt{12}\right)"),
    ("x^2+3x", "Plot", [-5.0, 5.0], "add", r"Plot\left(x^2+3x,\:Interval=\left(-5,5\right)\right)"),
    ("x^2+3x", "Differentiér", [], "add", r"\frac{\differentialD}{\differentialD x}\left(x^2+3x\right)"),
    ("x^2+3x", "Integrér", [], "add", r"\int\left(x^2+3x\right)\,\differentialD x"),
    ("x^2+3x=5", "Løs", [], "add", r"Løs\left(x^2+3x=5\right)"),
    ("x^2+3x=5", "Isolér", [], "add", r"Løs\left(x^2+3x=5,\:Variabel=x\right)"),
    ("x^2+3x=5", "Løs numerisk", [-3.0], "add", r"NumeriskLøs\left(x^2+3x=5,\:Variabel=x,\:StartGæt=-3\right)"),
    ("x^2+3x=5", "Løs i interval", [0.0, 5.0], "add", r"Løs\left(x^2+3x=5,\:Interval=\left(0,5\right)\right)"),
    ("x^2=2x", "Plot begge sider", [], "add", r"Plot\left(x^2,\:2x\right)"),
    ("x=51y+z", "Isolér", ["y"], "add", r"Løs\left(x=51y+z,\:Variabel=y\right)"),
    (r"f\left(x\right)=x^2", "Plot", [-1.0, 1.0], "add", r"Plot\left(f\left(x\right),\:Interval=\left(-1,1\right)\right)"),
    (r"f\left(x\right)=x^2", "Differentiér", [], "add", r"\frac{\differentialD}{\differentialD x}\left(f\left(x\right)\right)"),
    (r"f\left(x\right)=x^2", "Integrér", [], "add", r"\int\left(f\left(x\right)\right)\,\differentialD x"),
    (r"Plot\left(x^2\right)", "Ændr interval", [-2.0, 2.0], "edit", r"Plot\left(x^2,\:Interval=\left(-2,2\right)\right)"),
    (r"Plot\left(x^2,\:Interval=\left(-5,5\right)\right)", "Ændr interval", [0.0, 1.0], "edit", r"Plot\left(x^2,\:Interval=\left(0,1\right)\right)"),
    (r"Plot\left(x^2,\:Interval=\left(-5,5\right)\right)", "Tilføj funktion", ["2x"], "edit", r"Plot\left(x^2,\:2x,\:Interval=\left(-5,5\right)\right)"),
    (r"Løs\left(x^2+y=4\right)", "Ændr variabel", ["y"], "edit", r"Løs\left(x^2+y=4,\:Variabel=y\right)"),
    (r"NumeriskLøs\left(x^2=4,\:Variabel=x,\:StartGæt=1\right)", "Ændr startgæt", ["-3"], "edit", r"NumeriskLøs\left(x^2=4,\:Variabel=x,\:StartGæt=-3\right)"),
    (r"ExpReg\left(\left\lbrace0,1,2,3\right\rbrace,\:\left\lbrace2,6,18,54\right\rbrace\right)", "Skift model", ["Lineær"], "edit", r"LinReg\left(\left\lbrace0,1,2,3\right\rbrace,\:\left\lbrace2,6,18,54\right\rbrace\right)"),
    (r"Afstem\left(H_2+O_2\to H_2O\right)", "Opløsning", ["syre"], "edit", r"Afstem\left(H_2+O_2\to H_2O,\:syre\right)"),
    (r"Afstem\left(H_2+O_2\to H_2O,\:syre\right)", "Opløsning", ["Ingen"], "edit", r"Afstem\left(H_2+O_2\to H_2O\right)"),
    (r"BjerrumDiagram\left(2.15,\:7.2\right)", "Eksportér", [], "edit", r"BjerrumDiagram\left(2.15,\:7.2,\:export\right)"),
]


@pytest.mark.parametrize("latex, text, values, how, expected", CASES)
def test_buttons(latex, text, values, how, expected, monkeypatch):
    assert click(gui.ContextPanel(), latex, text, *values, monkeypatch=monkeypatch) == [(how, expected)]


@pytest.mark.parametrize("latex, text, values, how, expected", [c for c in CASES if "Bjerrum" not in c[0]])
def test_results_calculate(latex, text, values, how, expected):
    lines = [r"f\left(x\right)=x^2", expected] if r"f\left" in expected else [expected]
    rows = evaluate(*lines)
    assert rows and all(r[0] != "error" for r in rows), rows


@pytest.mark.parametrize("latex, text", [
    ("x^2+3x", "Afrund"),
    ("x^2+3x", "Konvertér"),
    ("x^2+3x", "Plot"),
    ("x^2+3y", "Differentiér"),
    ("x^2+3y=5", "Isolér"),
    ("x^2+3x=5", "Løs numerisk"),
    (r"Plot\left(x^2\right)", "Ændr interval"),
    (r"Plot\left(x^2\right)", "Tilføj funktion"),
    (r"ExpReg\left(\left\lbrace0,1\right\rbrace,\:\left\lbrace2,6\right\rbrace\right)", "Skift model"),
    (r"Afstem\left(H_2+O_2\to H_2O\right)", "Opløsning"),
])
def test_cancel_emits_nothing(latex, text, monkeypatch):
    assert click(gui.ContextPanel(), latex, text, monkeypatch=monkeypatch) == []


def test_export_twice_emits_nothing(monkeypatch):
    assert click(gui.ContextPanel(), r"BjerrumDiagram\left(2.15,\:export\right)", "Eksportér", monkeypatch=monkeypatch) == []


def test_split_call_keeps_nested_commas():
    assert gui.split_call(r"LinReg\left(\left\lbrace0,1\right\rbrace,\:\left\lbrace2,6\right\rbrace\right)") == ("LinReg", [r"\left\lbrace0,1\right\rbrace", r"\left\lbrace2,6\right\rbrace"])
    assert gui.split_call(r"Plot\left(f\left(x,y\right),\:Interval=\left(-5,5\right)\right)") == ("Plot", [r"f\left(x,y\right)", r"Interval=\left(-5,5\right)"])
    assert gui.split_call("x^2") == ("", [])


def regneark(w):
    w.stack.setCurrentIndex(1)
    settle(200)


def sheet(view, rows):
    js(view, f"setSheet({json.dumps(rows)}); true")
    settle(400)


def test_panel_is_not_in_a_dropdown_and_shows_when_sidebar_opens(window):
    regneark(window)
    parent, chain = window.context_panel.parentWidget(), []
    while parent is not None:
        chain.append(parent)
        parent = parent.parentWidget()
    assert window.context_sidebar in chain
    assert not any(isinstance(p, gui.Dropdown) for p in chain), [type(p).__name__ for p in chain]
    side = window.context_sidebar
    side.handle.setChecked(False)
    assert wait_for(lambda: side.panel.width() == gui.SIDEBAR_WIDTH, 3000)
    assert window.context_panel.isVisible()
    assert window.context_panel.hint.isVisible()


def test_isolate_end_to_end(window, monkeypatch):
    regneark(window)
    view = window.interpreter_view
    panel = window.context_panel
    sheet(view, [["code", r"F=m\cdot a", "formula"]])
    js(view, "focusLine(lines()[0], 'start'); true")
    settle(300)
    assert wait_for(lambda: "m" in panel.letters, 5000), panel.letters
    assert shows_equation(panel)
    answers(monkeypatch, "m")
    button(panel, "Isolér").click()
    assert wait_for(lambda: js(view, "lines().length") == 2, 5000)
    second = js(view, "latexOf(lines()[1])")
    assert "Variabel=m" in clean(second), second
    assert clean(second).startswith("Løs"), second
    result = lambda: js(view, "isOut(lines()[1].nextElementSibling) ? lines()[1].nextElementSibling.value : ''")
    assert wait_for(lambda: r"\frac{F}{a}" in clean(result()), 20000), result()


def test_plot_edits_line_in_place_end_to_end(window, monkeypatch):
    regneark(window)
    view, panel = window.interpreter_view, window.context_panel
    sheet(view, [["code", r"Plot\left(x^2\right)", "math"], ["code", "y", "math"]])
    js(view, "focusLine(lines()[0], 'start'); true")
    assert wait_for(lambda: shown(panel) == ["plot"], 5000), shown(panel)
    answers(monkeypatch, -2.0, 2.0)
    button(panel, "Ændr interval").click()
    first = lambda: clean(js(view, "latexOf(lines()[0])"))
    assert wait_for(lambda: r"Interval=\left(-2,2\right)" in first(), 5000), first()
    assert js(view, "lines().length") == 2
    assert wait_for(lambda: panel.args and "Interval" in panel.args[-1], 5000), panel.args
    answers(monkeypatch, "2x")
    button(panel, "Tilføj funktion").click()
    assert wait_for(lambda: r"2x,\:Interval" in first(), 5000), first()
    assert wait_for(lambda: js(view, "lines()[0].nextElementSibling?.classList.contains('out') ?? false"), 20000)
    js(view, "undo(); true")
    settle(300)
    assert "2x" not in first()
    assert r"Interval=\left(-2,2\right)" in first()


def test_tab_switch_updates_panel(window):
    regneark(window)
    panel = window.context_panel
    first = window.interpreter_view
    second = window.new_interpreter_tab()
    assert ready(second)
    settle(300)
    sheet(first, [["code", "hej med dig", "text"]])
    sheet(second, [["code", r"y=k\cdot x", "formula"]])
    js(second, "focusLine(lines()[0], 'start'); true")
    assert wait_for(lambda: panel.letters == ["k", "x", "y"] and shows_equation(panel), 5000), panel.letters
    window.interpreter_tabs.setCurrentIndex(0)
    assert window.interpreter_view is first
    assert wait_for(lambda: shows_hint(panel), 5000)
    window.interpreter_tabs.setCurrentIndex(1)
    assert window.interpreter_view is second
    assert wait_for(lambda: shows_equation(panel) and panel.letters == ["k", "x", "y"], 5000), panel.letters


def test_hidden_tab_does_not_drive_panel(window):
    regneark(window)
    panel = window.context_panel
    first = window.interpreter_view
    second = window.new_interpreter_tab()
    assert ready(second)
    sheet(second, [["code", r"y=k\cdot x", "formula"]])
    js(second, "focusLine(lines()[0], 'start'); true")
    assert wait_for(lambda: shows_equation(panel) and panel.letters == ["k", "x", "y"], 5000), panel.letters
    sheet(second, [["code", "hej med dig", "text"]])
    js(second, "focusLine(lines()[0], 'start'); true")
    assert wait_for(lambda: shows_hint(panel), 5000)
    bridge = first.findChild(gui._InterpreterBridge)
    reported = []
    bridge.contextChanged.connect(lambda latex, mode: reported.append((latex, mode)))
    sheet(first, [["code", r"F=m\cdot a", "formula"]])
    js(first, "sendContext(lines()[0]); true")
    assert wait_for(lambda: (r"F=m\cdot a", "formula") in reported, 5000), reported
    bridge.contextChanged.emit(r"F=m\cdot a", "formula")
    settle(300)
    assert shows_hint(panel)
    assert panel.letters == []
    assert window.interpreter_view is second
