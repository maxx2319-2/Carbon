import json
import re

from PySide6.QtWidgets import QPushButton

from test_stress_window import gui, isolated_settings, js, ready, settle, wait_for, window


def button(panel, text):
    return next(b for b in panel.findChildren(QPushButton) if b.text() == text)


def items(panel):
    return [panel.variable.itemText(i) for i in range(panel.variable.count())]


def shows_hint(panel):
    return not panel.hint.isHidden() and panel.equation.isHidden()


def shows_equation(panel):
    return panel.hint.isHidden() and not panel.equation.isHidden()


def clean(latex):
    return re.sub(r"\\textcolor\{[^}]*\}|\s", "", latex or "")


def test_formula_equation_shows_variables():
    panel = gui.ContextPanel()
    panel.show_context(r"F=m\cdot a", "formula")
    assert not panel.equation.isHidden()
    assert panel.hint.isHidden()
    assert items(panel) == ["F", "a", "m"]


def test_text_empty_and_function_lines_show_hint():
    panel = gui.ContextPanel()
    for latex, mode in (("hej med dig", "text"), ("", "math"), (r"Løs\left(x=2\right)", "math")):
        panel.show_context(r"F=m\cdot a", "formula")
        panel.show_context(latex, mode)
        assert shows_hint(panel), (latex, mode)


def test_expression_hides_equation():
    panel = gui.ContextPanel()
    panel.show_context(r"F=m\cdot a", "formula")
    panel.show_context("x+1", "math")
    assert panel.equation.isHidden()


def test_assignment_also_shows_equation_with_all_letters():
    panel = gui.ContextPanel()
    panel.show_context("x=51y+z", "math")
    assert not panel.equation.isHidden()
    assert not panel.expression.isHidden()
    assert not panel.units.isHidden()
    assert [panel.variable.itemText(i) for i in range(panel.variable.count())] == ["x", "y", "z"]


def test_isolate_on_assignment_emits_los_with_whole_line():
    panel = gui.ContextPanel()
    got = []
    panel.inserted.connect(got.append)
    panel.show_context("x=51y+z", "math")
    panel.variable.setCurrentIndex(panel.variable.findText("y"))
    button(panel, "Isolér").click()
    assert got == [r"Løs\left(x=51y+z,\:Variabel=y\right)"]


def test_half_typed_sqrt_shows_hint_without_raising():
    panel = gui.ContextPanel()
    panel.show_context(r"F=m\cdot a", "formula")
    panel.show_context(r"123\sqrt{\placeholder{}}", "math")
    assert not panel.hint.isHidden()
    assert panel.equation.isHidden()
    assert panel.expression.isHidden()


def test_isolate_emits_los_with_variable():
    panel = gui.ContextPanel()
    got = []
    panel.inserted.connect(got.append)
    panel.show_context(r"F=m\cdot a", "formula")
    panel.variable.setCurrentIndex(panel.variable.findText("m"))
    button(panel, "Isolér").click()
    assert got == [r"Løs\left(F=m\cdot a,\:Variabel=m\right)"]


def test_solve_emits_plain_los():
    panel = gui.ContextPanel()
    got = []
    panel.inserted.connect(got.append)
    panel.show_context(r"F=m\cdot a", "formula")
    button(panel, "Løs").click()
    assert got == [r"Løs\left(F=m\cdot a\right)"]


def test_second_equation_replaces_variables():
    panel = gui.ContextPanel()
    panel.show_context(r"F=m\cdot a", "formula")
    panel.show_context(r"y=k\cdot x", "formula")
    assert items(panel) == ["k", "x", "y"]
    panel.show_context(r"F=m\cdot a", "formula")
    assert items(panel) == ["F", "a", "m"]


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


def test_isolate_end_to_end(window):
    regneark(window)
    view = window.interpreter_view
    panel = window.context_panel
    sheet(view, [["code", r"F=m\cdot a", "formula"]])
    js(view, "focusLine(lines()[0], 'start'); true")
    settle(300)
    assert wait_for(lambda: "m" in items(panel), 5000), items(panel)
    assert shows_equation(panel)
    panel.variable.setCurrentIndex(panel.variable.findText("m"))
    button(panel, "Isolér").click()
    assert wait_for(lambda: js(view, "lines().length") == 2, 5000)
    second = js(view, "latexOf(lines()[1])")
    assert "Variabel=m" in clean(second), second
    assert clean(second).startswith("Løs"), second
    result = lambda: js(view, "isOut(lines()[1].nextElementSibling) ? lines()[1].nextElementSibling.value : ''")
    assert wait_for(lambda: r"\frac{F}{a}" in clean(result()), 20000), result()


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
    assert wait_for(lambda: items(panel) == ["k", "x", "y"] and shows_equation(panel), 5000), items(panel)
    window.interpreter_tabs.setCurrentIndex(0)
    assert window.interpreter_view is first
    assert wait_for(lambda: shows_hint(panel), 5000)
    window.interpreter_tabs.setCurrentIndex(1)
    assert window.interpreter_view is second
    assert wait_for(lambda: shows_equation(panel) and items(panel) == ["k", "x", "y"], 5000), items(panel)


def test_hidden_tab_does_not_drive_panel(window):
    regneark(window)
    panel = window.context_panel
    first = window.interpreter_view
    second = window.new_interpreter_tab()
    assert ready(second)
    sheet(second, [["code", r"y=k\cdot x", "formula"]])
    js(second, "focusLine(lines()[0], 'start'); true")
    assert wait_for(lambda: shows_equation(panel) and items(panel) == ["k", "x", "y"], 5000), items(panel)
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
    assert items(panel) == ["k", "x", "y"]
    assert window.interpreter_view is second
