import json

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton

from test_stress_window import gui, isolated_settings, js, settle, wait_for, window


def rows(view):
    return json.loads(js(view, "JSON.stringify(getSheet())"))


def codes(view):
    return [r[1] for r in rows(view) if r[0] == "code"]


def button(panel, text):
    return next(b for b in panel.findChildren(QPushButton) if b.text() == text)


def prepare(window, target, section):
    window.stack.setCurrentIndex(1)
    settle(200)
    view = window.interpreter_view
    js(view, f"setSheet({json.dumps([['code', '1'], target, ['code', '7']])}); run(); true")
    assert wait_for(lambda: rows(view)[1][0] == "result")
    js(view, "focusLine(lines()[1]); true")
    panel = window.context_panel
    assert wait_for(lambda: panel.latex == target[1] and getattr(panel, section).isVisibleTo(panel), 5000)
    return view, panel


def result_of(view, target, call):
    def done():
        r = rows(view)
        at = [i for i, row in enumerate(r) if row[0] == "code"]
        return len(at) == 4 and r[at[2]][1] == call and at[2] + 1 < len(r) and r[at[2] + 1][0] != "code"
    assert wait_for(done), rows(view)
    assert codes(view) == ["1", target, call, "7"]
    r = rows(view)
    return r[r.index(["code", call]) + 1]


def test_isolate_chosen_variable(window):
    view, panel = prepare(window, ["code", r"F=m\cdot a", "formula"], "equation")
    assert [panel.variable.itemText(i) for i in range(panel.variable.count())] == ["F", "a", "m"]
    panel.variable.setCurrentText("m")
    button(panel, "Isolér").click()
    kind, latex = result_of(view, r"F=m\cdot a", r"Løs\left(F=m\cdot a,\:Variabel=m\right)")
    assert kind == "result"
    assert latex.replace(" ", "").endswith(r"m=\frac{F}{a}")


def test_solve_gives_a_result(window):
    view, panel = prepare(window, ["code", r"F=m\cdot a", "formula"], "equation")
    button(panel, "Løs").click()
    kind, latex = result_of(view, r"F=m\cdot a", r"Løs\left(F=m\cdot a\right)")
    assert kind == "result"
    assert "Error" not in latex


def test_convert_inserts_after_result_row_and_undoes(window):
    view, panel = prepare(window, ["code", "3[km]"], "units")
    js(view, "window.oldOut = lines()[1].nextElementSibling; window.undoBefore = undoStack.length; true")
    assert js(view, "isOut(oldOut)")
    panel.unit.setText("m")
    button(panel, "Konvertér").click()
    assert js(view, "lines()[2].previousElementSibling === oldOut && latexOf(lines()[3]) === '7'")
    kind, latex = result_of(view, "3[km]", r"EnhedKonvertering\left(3[km],\:m\right)")
    assert kind == "result"
    assert r"3000\ m" in latex
    assert js(view, "undoStack.length") == js(view, "undoBefore") + 1
    assert wait_for(window.undo_btn.isEnabled, 5000)
    window.undo_btn.click()
    assert wait_for(lambda: codes(view) == ["1", "3[km]", "7"], 5000)


def test_si_button(window):
    view, panel = prepare(window, ["code", "3[km]"], "units")
    button(panel, "SI").click()
    kind, latex = result_of(view, "3[km]", r"EnhedKonvertering\left(3[km],\:SI\right)")
    assert kind == "result"
    assert r"3000\ m" in latex


def test_simplify(window):
    view, panel = prepare(window, ["code", r"\sqrt{12}+\sqrt{27}"], "expression")
    button(panel, "Simplificér").click()
    kind, latex = result_of(view, r"\sqrt{12}+\sqrt{27}", r"Simplificer\left(\sqrt{12}+\sqrt{27}\right)")
    assert kind == "result"
    assert "8.66" in latex


def test_round_to_chosen_decimals(window):
    view, panel = prepare(window, ["code", "3.14159"], "expression")
    panel.decimals.setValue(2)
    button(panel, "Afrund").click()
    kind, latex = result_of(view, "3.14159", r"Round\left(3.14159,\:2\right)")
    assert kind == "result"
    assert latex.endswith(r"\mathrm{3.14}")


def test_plot_expression(window):
    view, panel = prepare(window, ["code", "x^2"], "expression")
    assert panel.plot.isVisibleTo(panel)
    panel.plot.click()
    kind, data = result_of(view, "x^2", r"Plot\left(x^2\right)")
    assert kind == "plot"
    assert len(json.loads(data)["functions"]) == 1
    assert js(view, "lines()[2].nextElementSibling.classList.contains('plot')")


def test_plot_both_sides(window):
    view, panel = prepare(window, ["code", "x^2=4", "formula"], "equation")
    assert panel.plot_both.isVisibleTo(panel)
    panel.plot_both.click()
    kind, data = result_of(view, "x^2=4", r"Plot\left(x^2,\:4\right)")
    assert kind == "plot"
    assert [f["label"] for f in json.loads(data)["functions"]] == ["x^{2}", "4"]


def test_convert_assignment_uses_the_name(window):
    view, panel = prepare(window, ["code", "v=5[m]"], "units")
    assert panel.expr == "v"
    panel.unit.setText("cm")
    button(panel, "Konvertér").click()
    kind, latex = result_of(view, "v=5[m]", r"EnhedKonvertering\left(v,\:cm\right)")
    assert kind == "result"
    assert r"500\ cm" in latex


def test_convert_to_compound_unit(window):
    view, panel = prepare(window, ["code", "5[m/s]"], "units")
    panel.unit.setText("km/min")
    button(panel, "Konvertér").click()
    kind, latex = result_of(view, "5[m/s]", r"EnhedKonvertering\left(5[m/s],\:km/min\right)")
    assert kind == "result"
    assert "0.3" in latex


@pytest.mark.xfail(strict=True, reason="Round kan ikke tage imod enhed: Round does not accept quantities with units yet")
def test_round_quantity_with_unit(window):
    view, panel = prepare(window, ["code", "5.1234[m]"], "expression")
    panel.decimals.setValue(2)
    button(panel, "Afrund").click()
    kind, latex = result_of(view, "5.1234[m]", r"Round\left(5.1234[m],\:2\right)")
    assert kind == "result"
    assert r"5.12\ m" in latex


def test_panel_is_visible_when_right_sidebar_opens(window):
    view, panel = prepare(window, ["code", r"F=m\cdot a", "formula"], "equation")
    side = window.context_sidebar
    QTest.mouseClick(side.handle, Qt.LeftButton)
    assert wait_for(lambda: side.panel.width() == gui.SIDEBAR_WIDTH, 3000)
    assert not [w for w in side.findChildren(gui.Dropdown) if w.isAncestorOf(panel)]
    assert panel.isVisible()
    assert button(panel, "Isolér").isVisible()
