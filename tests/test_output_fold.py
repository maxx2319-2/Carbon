import json

from test_regneark_editor import js, pump, view

ROWS = [["code", "1+1"], ["result", r"\Rightarrow 2"], ["code", "2+2"], ["result", r"\Rightarrow 4"], ["code", "x"]]


def sheet(view, rows=ROWS):
    js(view, f"setSheet({json.dumps(rows)}); true")
    pump()


def click_gutter(view, line):
    js(view, f"""{{
        const l = lines()[{line}], r = l.getBoundingClientRect();
        l.dispatchEvent(new PointerEvent("pointerdown", {{bubbles: true, cancelable: true, clientX: r.left - 10, clientY: r.top + 5}}));
        window.dispatchEvent(new PointerEvent("pointerup"));
    }} true""")
    pump()


def arrows(view):
    return json.loads(js(view, "JSON.stringify(lines().map(l => getComputedStyle(l, '::before').content.match(/[\\u25BE\\u25B8]/)?.[0] ?? ''))"))


def shown(view):
    return json.loads(js(view, "JSON.stringify([...editor.querySelectorAll('.out')].map(o => o.offsetHeight > 0))"))


def test_only_lines_with_output_get_an_arrow(view):
    sheet(view)
    assert arrows(view) == ["▾", "▾", ""]


def test_clicking_the_arrow_hides_only_that_lines_output(view):
    sheet(view)
    click_gutter(view, 0)
    assert shown(view) == [False, True]
    assert arrows(view) == ["▸", "▾", ""]
    click_gutter(view, 0)
    assert shown(view) == [True, True]
    assert arrows(view) == ["▾", "▾", ""]


def test_output_stays_hidden_after_running_again(view):
    sheet(view)
    click_gutter(view, 0)
    js(view, f"showOutput({json.dumps(ROWS)}, lines()); true")
    pump()
    assert shown(view) == [False, True]


def test_hidden_state_is_saved_and_loaded(view):
    sheet(view)
    click_gutter(view, 1)
    saved = json.loads(js(view, "JSON.stringify(getSheet())"))
    assert saved[0] == ["code", "1+1"]
    assert saved[2] == ["code", "2+2", "math", "hidden"]
    sheet(view, [["code", "1+1"]])
    sheet(view, saved)
    assert shown(view) == [True, False]
    assert json.loads(js(view, "JSON.stringify(getSheet())")) == saved


def test_hidden_output_stays_hidden_in_pdf(view):
    sheet(view)
    click_gutter(view, 0)
    js(view, "preparePrint('t', 'c'); true")
    pump()
    assert shown(view) == [False, True]


def test_sections_still_fold_and_unfold_in_pdf(view):
    sheet(view, [["code", r"\text{Afsnit}", "section", "1"], ["code", "1+1"], ["result", r"\Rightarrow 2"], ["code", "x"]])
    folded = "JSON.stringify([...editor.children].map(el => el.classList.contains('folded')))"
    click_gutter(view, 0)
    assert json.loads(js(view, folded)) == [False, True, True, False]
    click_gutter(view, 0)
    assert json.loads(js(view, folded)) == [False, False, False, False]
    click_gutter(view, 0)
    js(view, "preparePrint('t', 'c'); true")
    pump()
    assert json.loads(js(view, folded)) == [False, False, False, False]


def test_hiding_output_marks_sheet_dirty(view):
    sheet(view)
    js(view, "markSaved(); true")
    assert js(view, "JSON.stringify(getSheet()) === savedSheet") is True
    click_gutter(view, 0)
    assert js(view, "JSON.stringify(getSheet()) === savedSheet") is False
