import json

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from test_regneark_editor import js, press, pump
from test_regneark_modes import load, sent
from test_wrap_audit import view, state, focus, loaded_cleanly, typed

SUM = "x=" + "+".join(str(n) for n in range(100, 160))
LIST = r"x=\left\lbrace" + ",".join(str(n) for n in range(100, 180)) + r"\right\rbrace"
CALL = r"Løs\left(" + "+".join(f"{n}\\cdot x" for n in range(10, 40)) + r"=5,Variabel=x\right)"
NESTED = r"y=\left(" + "+".join(f"\\left({n}+x\\right)" for n in range(10, 40)) + r"\right)"


def joined(view):
    return json.loads(js(view, "JSON.stringify(lines().filter(l => !isCont(l)).map(l => paragraphOf(l).map(latexOf).reduce(joinLatex)))"))


def where(view):
    return json.loads(js(view, "JSON.stringify([lines().indexOf(document.activeElement), document.activeElement.position, lead(document.activeElement), trail(document.activeElement)])"))


def fits(view):
    return all(r["fits"] for r in state(view))


def settled(view):
    for _ in range(50):
        if js(view, "lines().every(l => !tooWide(l))"):
            return
        pump(100)


def opened(view, raw):
    load(view, [raw])
    pump(400)


def test_long_sum_wraps_at_operators(view):
    opened(view, SUM)
    rows = state(view)
    assert len(rows) > 1 and all(r["cont"] for r in rows[1:])
    assert fits(view)
    assert joined(view) == [SUM]
    assert not any(r"\left." in r["raw"] for r in rows)
    loaded_cleanly(view)


def test_long_list_wraps_inside_the_braces(view):
    opened(view, LIST)
    rows = state(view)
    assert len(rows) > 1
    assert fits(view)
    assert rows[0]["raw"].endswith(r"\right.") and rows[-1]["raw"].startswith(r"\left.")
    assert joined(view) == [LIST]
    loaded_cleanly(view)


def test_long_call_wraps_inside_the_parenthesis(view):
    opened(view, CALL)
    assert len(state(view)) > 1
    assert fits(view)
    assert joined(view) == [CALL]
    loaded_cleanly(view)


def test_nested_parentheses_wrap_and_join_back(view):
    opened(view, NESTED)
    assert len(state(view)) > 1
    assert fits(view)
    assert joined(view) == [NESTED]
    loaded_cleanly(view)


def test_the_whole_statement_is_run_on_its_first_row(view):
    load(view, [LIST], ["y=2"])
    pump(400)
    n = len(state(view))
    assert sent(view) == [LIST] + [""] * (n - 2) + ["y=2"]


def test_a_loop_reruns_a_wrapped_statement_by_its_first_row_number(view):
    from gui import Latex_to_calc
    import interpreter
    load(view, ["x=0"], [r"x=x+1+0\cdot\left(" + "+".join(str(n) for n in range(100, 180)) + r"\right)"], [r"Loop\left(2,2,5\right)"], ["x"])
    pump(400)
    assert len(state(view)) > 4
    text = sent(view)
    out = interpreter.EV().ev("\n".join(Latex_to_calc(line) for line in text))
    assert out[len(text) - 1].value == 5.0


def test_result_of_a_wrapped_statement_goes_under_its_last_row(view):
    load(view, [LIST], ["y=2"])
    pump(400)
    n = len(state(view)) - 1
    js(view, f"showOutput([['code'], ['result', '5'], ...Array({n - 1}).fill(['code']), ['code'], ['result', '2']], lines()); true")
    pump(200)
    assert js(view, f"lines().slice(0, {n - 1}).every(l => !isOut(l.nextElementSibling)) && lines()[{n - 1}].nextElementSibling.value === '5' && lines()[{n}].nextElementSibling.value === '2'")


def test_suggestions_on_a_wrapped_row_know_the_function(view):
    opened(view, CALL)
    js(view, "focusLine(lines().at(-1), 'start'); true")
    pump(200)
    typed(view, "Va")
    assert js(view, "matches.includes('Variabel =')")


def test_saving_keeps_the_statement_on_one_line(view):
    load(view, [CALL], ["y=2"])
    pump(400)
    assert json.loads(js(view, "JSON.stringify(getSheet())")) == [["code", CALL], ["code", "y=2"]]


def test_result_goes_under_the_last_row_and_folding_survives(view):
    load(view, [LIST])
    pump(400)
    n = len(state(view))
    js(view, f"showOutput([['code'], ['result', '5'], ...Array({n - 1}).fill(['code'])], lines()); true")
    pump(200)
    assert js(view, "isOut(lines().at(-1).nextElementSibling) && lines().every((l, i, all) => l === all.at(-1) || !isOut(l.nextElementSibling))")
    js(view, "lines().at(-1).dataset.hideOut = '1'; true")
    sheet = json.loads(js(view, "JSON.stringify(getSheet())"))
    assert sheet == [["code", LIST, "math", "hidden"], ["result", "5"]]
    js(view, f"setSheet({json.dumps(sheet)}); true")
    pump(400)
    assert len(state(view)) == n
    assert js(view, "lines().at(-1).dataset.hideOut === '1' && lines().filter(l => l.dataset.hideOut).length === 1 && isOut(lines().at(-1).nextElementSibling)")
    loaded_cleanly(view)


def test_typing_a_long_list_wraps_and_keeps_the_caret_at_the_end(view):
    load(view, [""])
    QTest.keyClicks(view.focusProxy(), "x={" + ",".join(str(n) for n in range(100, 150)))
    settled(view)
    pump(300)
    rows = state(view)
    assert len(rows) > 1
    assert fits(view)
    assert joined(view) == [r"x=\left\lbrace" + ",".join(str(n) for n in range(100, 150)) + r"\right\rbrace"]
    row, pos, _, end = where(view)
    assert row == len(rows) - 1 and pos == end - 1


def test_typing_in_the_middle_of_a_wrapped_call_rewraps_it(view):
    opened(view, CALL)
    focus(view, 0, 6)
    QTest.keyClicks(view.focusProxy(), "1234567")
    pump(800)
    assert fits(view)
    assert "1234567" in joined(view)[0]
    assert joined(view)[0].replace("1234567", "") == CALL


def test_caret_never_sits_outside_the_invisible_parenthesis(view):
    opened(view, LIST)
    focus(view, 1, 0)
    row, pos, start, _ = where(view)
    assert row == 1 and pos == start > 0
    press(view, Qt.Key_End)
    row, pos, _, end = where(view)
    assert pos == end


def test_arrow_keys_cross_wrapped_rows(view):
    opened(view, LIST)
    js(view, "focusLine(lines()[0]); true")
    pump(200)
    row, pos, _, end = where(view)
    assert row == 0 and pos == end
    press(view, Qt.Key_Right)
    row, pos, start, _ = where(view)
    assert row == 1 and pos == start
    press(view, Qt.Key_Left)
    row, pos, _, end = where(view)
    assert row == 0 and pos == end


def test_backspace_at_row_start_deletes_the_last_character_above(view):
    opened(view, LIST)
    js(view, "focusLine(lines()[1], 'start'); true")
    pump(200)
    last = js(view, "lines()[0].getValue(trail(lines()[0]) - 1, trail(lines()[0]), 'latex')")
    head = joined(view)[0]
    press(view, Qt.Key_Backspace)
    pump(600)
    assert fits(view)
    after = joined(view)[0]
    assert len(after) == len(head) - len(last)
    assert r"\left." not in after and r"\right." not in after


def test_copying_the_wrapped_rows_gives_the_statement(view):
    opened(view, CALL)
    js(view, "selectAll(); true")
    pump(200)
    assert js(view, "selectedText()") == CALL


def test_deleting_a_selection_across_rows_keeps_the_parenthesis(view):
    opened(view, LIST)
    assert len(state(view)) >= 3
    js(view, "clearSel(); startSel(lines()[0]); sel.anchor = {mf: lines()[0], offset: trail(lines()[0]) - 4}; sel.focus = {mf: lines()[1], offset: lead(lines()[1]) + 4}; true")
    js(view, "reflow(deleteSel()); record(); true")
    pump(400)
    out = joined(view)[0]
    assert out.startswith(r"x=\left\lbrace") and out.endswith(r"\right\rbrace")
    assert r"\left." not in out and r"\right." not in out


def test_enter_inside_a_wrapped_list_splits_it_into_two_lines(view):
    opened(view, LIST)
    js(view, "focusLine(lines()[1], 'start'); lines()[1].position = lead(lines()[1]) + 2; true")
    pump(200)
    press(view, Qt.Key_Return)
    pump(600)
    parts = joined(view)
    assert len(parts) == 2
    assert parts[0].startswith(r"x=\left\lbrace") and parts[0].endswith(r"\right.")
    assert parts[1].startswith(r"\left.") and parts[1].endswith(r"\right\rbrace")
    assert joined(view)[0][:-7] + parts[1][6:] == LIST


def test_undo_restores_the_wrapped_rows(view):
    opened(view, LIST)
    before = state(view)
    js(view, "focusLine(lines().at(-1)); true")
    pump(200)
    QTest.keyClicks(view.focusProxy(), "5")
    pump(600)
    js(view, "undo(); true")
    pump(600)
    assert [r["raw"] for r in state(view)] == [r["raw"] for r in before]


def test_formula_wraps_inside_parentheses(view):
    load(view, [NESTED, "formula"])
    pump(400)
    assert len(state(view)) > 1
    assert fits(view)


def test_unbreakable_math_stops_at_the_edge(view):
    for mode in ["math", "formula"]:
        load(view, [r"\sqrt{" + "1" * 40 + "}", mode])
        js(view, "focusLine(lines()[0]); lines()[0].position = lines()[0].lastOffset - 1; true")
        pump(200)
        QTest.keyClicks(view.focusProxy(), "2" * 120)
        pump(600)
        assert len(state(view)) == 1
        assert fits(view), mode
