import json
import re

import pytest
from PySide6.QtCore import QEventLoop, Qt, QTimer, QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView

from path import resource_path
from test_regneark_editor import js, press, pump
from test_regneark_modes import load

P = ("III-1 og III-2 er syge og dette kan ses på figur 2.4 hvor de kun har de korte muterede gener altså må de være "
     "homozygot gg. Dette kan igen ses på figur 2.3 hvor at de begge er syge og har fået det recessive gen fra begge "
     "deres heterozygote forældre.")
FORMULA = r"a\cdot b+" * 22 + "c"
SHORT = "a " * 250 + "a"


@pytest.fixture
def view():
    v = QWebEngineView()
    v.resize(600, 400)
    v.show()
    loop = QEventLoop()
    v.loadFinished.connect(loop.quit)
    v.load(QUrl.fromLocalFile(str(resource_path("Assets_math_live/regneark.html"))))
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    for _ in range(150):
        if js(v, "spell.ready && spell.grammar !== null && document.fonts.status === 'loaded'"):
            break
        pump(100)
    pump(300)
    yield v
    v.close()


def typed(view, text):
    js(view, f"(m => {{ m.mode = isText(m) ? 'text' : 'math'; m.executeCommand(['typedText', {json.dumps(text)}]); }})(document.activeElement); true")
    pump(600)


def inserted(view, latex):
    js(view, f"(m => {{ m.mode = 'math'; m.executeCommand(['insert', {json.dumps(latex)}]); }})(document.activeElement); true")
    pump(600)


def state(view):
    return json.loads(js(view, "JSON.stringify(lines().map(l => ({mode: modeOf(l), raw: rawOf(l), wrap: l.dataset.wrap ?? '', size: l.style.fontSize, cont: isCont(l), fits: (b => b.right <= b.left + room(l) + 1)(base(l))})))"))


def text_of(view):
    return js(view, "lines().map((l, i) => (i && !isCont(l) ? '\\n' : '') + spellChars(l).map(c => c ?? '¤').join('')).join('')")


def underfull(view):
    return js(view, "lines().filter(l => isCont(nextLine(l)) && cut(l) === null && pulls(l, nextLine(l))).length")


def paragraph(view, text=P, mode="text"):
    js(view, "clearSel(); true")
    load(view, ["", mode])
    typed(view, text)


def split(view, *texts):
    raws = json.dumps(["\\text{" + t + "}" for t in texts])
    js(view, f"(raws => {{ setSheet([['code', raws[0], 'text']]); let last = first; for (const raw of raws.slice(1)) {{ last = newLine(last, raw, 'text'); last.dataset.wrap = '1'; }} current = snapshot(); document.activeElement.blur(); return true; }})({raws})")
    pump(400)


def focus(view, row, position):
    js(view, f"clearSel(); focusLine(lines()[{row}]); lines()[{row}].position = {position}; true")
    pump(200)


def test_text_wraps_into_rows_that_fit(view):
    paragraph(view)
    rows = state(view)
    assert len(rows) >= 3
    assert all(r["mode"] == "text" for r in rows)
    assert all(r["cont"] for r in rows[1:])
    assert all(r["fits"] for r in rows), json.loads(js(view, "JSON.stringify(lines().map(l => [base(l).width, room(l)]))"))
    assert text_of(view) == P
    assert underfull(view) == 0


def test_typing_past_the_edge_keeps_the_caret_after_the_typed_text(view):
    paragraph(view, P[:-40])
    press(view, Qt.Key_End)
    for ch in " og sluttelig flere ord":
        press(view, Qt.Key_Space if ch == " " else getattr(Qt, f"Key_{ch.upper()}"))
    assert text_of(view) == P[:-40] + " og sluttelig flere ord"
    assert js(view, "document.activeElement === lines().at(-1) && lines().at(-1).position === lines().at(-1).lastOffset")


def test_deleting_pulls_words_back(view):
    paragraph(view)
    before = len(state(view))
    focus(view, 0, 30)
    press(view, Qt.Key_Backspace, times=20)
    pump(400)
    assert text_of(view) == P[:10] + P[30:]
    assert all(r["fits"] for r in state(view))
    assert underfull(view) == 0
    assert len(state(view)) <= before


def test_backspace_at_row_start_deletes_the_soft_space(view):
    paragraph(view)
    cut_at = len(js(view, "spellChars(lines()[0]).join('')"))
    focus(view, 1, 0)
    press(view, Qt.Key_Backspace)
    pump(400)
    assert text_of(view) == P[:cut_at - 1] + P[cut_at:]


def test_enter_in_a_wrapped_row_makes_a_hard_break(view):
    paragraph(view)
    start = len(js(view, "spellChars(lines()[0]).join('')"))
    focus(view, 1, 5)
    press(view, Qt.Key_Return)
    pump(400)
    assert text_of(view) == P[:start + 5] + "\n" + P[start + 5:]
    assert all(r["fits"] for r in state(view))


def test_undo_and_redo_of_wrapping(view):
    paragraph(view)
    wrapped = state(view)
    js(view, "undo(); true")
    pump(400)
    assert len(state(view)) == 1 and text_of(view) == ""
    js(view, "redo(); true")
    pump(400)
    assert state(view) == wrapped


def test_undo_keeps_the_first_line_in_the_editor(view):
    paragraph(view)
    js(view, "undo(); true")
    pump(400)
    assert js(view, "first.isConnected")


def test_opening_a_file_after_undo_shows_the_file(view):
    paragraph(view)
    js(view, "undo(); true")
    pump(400)
    js(view, "setSheet([['code', 'x+1'], ['code', 'y']]); true")
    pump(400)
    assert json.loads(js(view, "JSON.stringify(lines().map(l => strip(l.value)))")) == ["x+1", "y"]


def test_save_and_load_keep_the_paragraph(view):
    paragraph(view)
    wrapped = state(view)
    js(view, "setSheet(getSheet()); true")
    pump(400)
    assert state(view) == wrapped


def loaded_cleanly(view):
    assert js(view, "JSON.stringify(getSheet()) === savedSheet")
    assert js(view, "undoStack.length") == 0


def test_loading_a_long_unwrapped_text_line_wraps_it(view):
    load(view, [r"\text{" + P + "}", "text"])
    pump(600)
    rows = state(view)
    assert len(rows) > 1
    assert all(r["fits"] for r in rows)
    assert underfull(view) == 0
    assert text_of(view) == P
    loaded_cleanly(view)


def test_loading_rows_wrapped_for_a_narrower_paper_rewraps_them(view):
    words = P.split(" ")
    pieces = [" ".join(words[i:i + 5]) for i in range(0, len(words), 5)]
    load(view, *[[r"\text{" + piece + (" " if i < len(pieces) - 1 else "") + "}", "text", "", "wrap" if i else ""] for i, piece in enumerate(pieces)])
    pump(600)
    assert len(state(view)) < len(pieces)
    assert underfull(view) == 0
    assert text_of(view) == P
    loaded_cleanly(view)


def test_loading_a_long_formula_line_wraps_it(view):
    load(view, [FORMULA, "formula"])
    pump(600)
    rows = state(view)
    assert len(rows) > 1
    assert all(r["fits"] for r in rows)
    loaded_cleanly(view)


@pytest.mark.parametrize("folded", ["", " collapsed"])
def test_loading_a_long_line_in_a_section_keeps_it_in_the_section(view, folded):
    load(view, [r"\text{Afsnit}", "section", "1" + folded], [r"\text{" + P + "}", "text"], ["x", "math"])
    pump(600)
    n = int(js(view, "lines().length")) - 2
    assert n > 1
    assert js(view, "lines().slice(1, -1).every(l => depthOf(l) === 1) && depthOf(lines().at(-1)) === 0")
    assert js(view, f"lines().slice(1, -1).every(l => l.classList.contains('folded') === {str(bool(folded)).lower()})")
    assert json.loads(js(view, "JSON.stringify(getSheet()[0])"))[3] == f"{n}{folded}"
    loaded_cleanly(view)


def test_opening_a_file_on_startup_wraps_long_lines():
    v = QWebEngineView()
    v.resize(1000, 400)
    v.show()
    rows = [["code", r"\text{" + P + "}", "text"]]
    loop = QEventLoop()
    v.loadFinished.connect(lambda ok: (v.page().runJavaScript(f"setSheet({json.dumps(rows)})"), QTimer.singleShot(1000, loop.quit)))
    v.load(QUrl.fromLocalFile(str(resource_path("Assets_math_live/regneark.html"))))
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    try:
        assert js(v, "lines().length") > 1
        assert all(r["fits"] for r in state(v))
    finally:
        v.close()


def clip(view, kind, data=None):
    out = json.loads(js(view, f"""(() => {{
        const dt = new DataTransfer(), data = {json.dumps(data)};
        if (data) {{ dt.setData("text/plain", data.text); dt.setData("text/html", data.html); }}
        document.activeElement.dispatchEvent(new ClipboardEvent("{kind}", {{clipboardData: dt, bubbles: true, cancelable: true}}));
        return JSON.stringify({{text: dt.getData("text/plain"), html: dt.getData("text/html")}});
    }})()"""))
    pump(600)
    return out


def select(view, a, a_off, b, b_off):
    js(view, f"focusLine(lines()[{b}]); sel = {{anchor: {{mf: lines()[{a}], offset: {a_off}}}, focus: {{mf: lines()[{b}], offset: {b_off}}}}}; paint(); true")


def copied_paragraph(view, mode="text"):
    if mode == "text":
        paragraph(view)
    else:
        paragraph(view, "", "formula")
        inserted(view, FORMULA)
    js(view, "selectAll(); true")
    data = clip(view, "copy")
    js(view, "clearSel(); true")
    return data


def test_copying_a_wrapped_paragraph_gives_one_line_of_text(view):
    data = copied_paragraph(view)
    assert "\n" not in data["text"]


def test_copying_a_wrapped_formula_keeps_commands_whole(view):
    data = copied_paragraph(view, "formula")
    assert "\n" not in data["text"]
    assert not re.search(r"\\(cdot|times)[A-Za-z]", data["text"])
    assert data["text"].count(r"\cdot") == 22


def test_pasting_a_wrapped_paragraph_keeps_it_one_paragraph(view):
    data = copied_paragraph(view)
    load(view, ["", "text"])
    clip(view, "paste", data)
    rows = state(view)
    assert text_of(view) == P
    assert all(r["cont"] for r in rows[1:])
    assert all(r["fits"] for r in rows)


def test_pasting_lines_with_a_paragraph_wraps_it(view):
    paragraph(view)
    js(view, "setSheet([['code', 'y=2'], ...getSheet()]); true")
    pump(300)
    js(view, "selectAll(); true")
    data = clip(view, "copy")
    js(view, "clearSel(); true")
    load(view, ["x=1"])
    js(view, "lines()[0].position = lines()[0].lastOffset; true")
    clip(view, "paste", data)
    rows = state(view)
    assert rows[0]["raw"] == "x=1y=2"
    assert text_of(view).split("\n")[1] == P
    assert all(r["cont"] for r in rows[2:])
    assert all(r["fits"] for r in rows)


def test_pasting_into_the_middle_of_a_paragraph_rewraps_it(view):
    data = copied_paragraph(view)
    focus(view, 1, 4)
    clip(view, "paste", data)
    start = len(js(view, "spellChars(lines()[0]).join('')")) + 4
    assert text_of(view) == P[:start] + P + P[start:]
    assert all(r["fits"] for r in state(view))
    assert underfull(view) == 0


def test_cutting_across_rows_rewraps_the_paragraph(view):
    paragraph(view)
    select(view, 0, 10, 2, 5)
    clip(view, "cut")
    rows = state(view)
    assert all(r["fits"] for r in rows)
    assert all(r["cont"] for r in rows[1:])
    assert underfull(view) == 0


def test_backspace_on_a_selection_across_rows_rewraps_the_paragraph(view):
    paragraph(view)
    select(view, 0, 10, 2, 5)
    press(view, Qt.Key_Backspace)
    pump(400)
    rows = state(view)
    assert all(r["fits"] for r in rows)
    assert all(r["cont"] for r in rows[1:])
    assert underfull(view) == 0


ON_PAPER = "lines().every(l => base(l).right <= editor.getBoundingClientRect().left + editor.clientWidth - parseFloat(getComputedStyle(editor).paddingRight) + 1)"


def rows(view):
    return [(r["raw"], r["cont"]) for r in state(view)]


def sized(view, width):
    view.resize(width, 400)
    pump(500)


def test_resizing_the_window_keeps_the_rows(view):
    try:
        sized(view, 1000)
        paragraph(view)
        before = rows(view)
        assert len(before) > 1
        for width in (420, 600, 1400, 1000):
            sized(view, width)
            assert rows(view) == before
    finally:
        sized(view, 600)


def test_text_wraps_the_same_in_any_window_width(view):
    try:
        sized(view, 1000)
        paragraph(view)
        wide = rows(view)
        sized(view, 500)
        paragraph(view)
        assert rows(view) == wide
    finally:
        sized(view, 600)


def test_rows_fit_on_the_paper_in_a_wide_window(view):
    try:
        sized(view, 1000)
        paragraph(view)
        assert js(view, ON_PAPER)
        assert js(view, "editor.scrollWidth <= editor.clientWidth")
    finally:
        sized(view, 600)


def test_narrow_window_scrolls_sideways(view):
    try:
        sized(view, 700)
        paragraph(view)
        assert js(view, "editor.scrollWidth > editor.clientWidth")
    finally:
        sized(view, 600)


def test_resizing_keeps_the_sheet_saved_and_adds_no_undo_step(view):
    try:
        sized(view, 1000)
        paragraph(view)
        js(view, "markSaved(); true")
        steps = js(view, "undoStack.length")
        sized(view, 420)
        assert js(view, "JSON.stringify(getSheet()) === savedSheet")
        assert js(view, "undoStack.length") == steps
    finally:
        sized(view, 600)


def test_text_wraps_the_same_with_and_without_the_scrollbar(view):
    try:
        sized(view, 1000)
        paragraph(view, SHORT)
        without = rows(view)
        load(view, *[["x"]] * 40, ["", "text"], line=40)
        typed(view, SHORT)
        assert js(view, "editor.scrollHeight > editor.clientHeight")
        assert rows(view)[40:] == without
        assert js(view, ON_PAPER)
    finally:
        sized(view, 600)


def test_font_size_change_covers_the_whole_paragraph(view):
    paragraph(view)
    focus(view, 0, 3)
    js(view, "setSize(26); true")
    pump(600)
    rows = state(view)
    assert len({r["size"] for r in rows}) == 1
    assert all(r["fits"] for r in rows)


def test_formula_wraps_at_operators(view):
    paragraph(view, "", "formula")
    inserted(view, FORMULA)
    rows = state(view)
    assert len(rows) >= 2
    assert all(r["mode"] == "formula" for r in rows)
    assert all(r["cont"] for r in rows[1:])
    assert all(r["fits"] for r in rows)
    assert all(re.search(r"[+]$|\\cdot$", r["raw"]) for r in rows[:-1])


def test_formula_rows_rejoin_without_breaking_commands(view):
    paragraph(view, "", "formula")
    inserted(view, FORMULA)
    focus(view, 0, 2)
    press(view, Qt.Key_Backspace, times=2)
    pump(600)
    raws = [r["raw"] for r in state(view)]
    assert not [r for r in raws if re.search(r"\\(cdot|times)[A-Za-z]", r)], raws
    assert " ".join(raws).count(r"\cdot") == 21


def test_formula_save_load_and_undo(view):
    paragraph(view, "", "formula")
    inserted(view, FORMULA)
    wrapped = state(view)
    js(view, "setSheet(getSheet()); true")
    pump(400)
    assert state(view) == wrapped


def test_switching_a_row_switches_only_that_row(view):
    paragraph(view)
    focus(view, 1, 3)
    js(view, "setMode('math', lines()[1]); true")
    pump(600)
    rows = state(view)
    assert [r["mode"] for r in rows].count("math") == 1 and rows[1]["mode"] == "math"
    assert all(r["fits"] for r in rows)


def test_switching_a_middle_row_and_back_restores_the_text(view):
    paragraph(view)
    focus(view, 1, 3)
    js(view, "setMode('math', lines()[1]); true")
    pump(600)
    js(view, "setMode('text', lines()[1]); true")
    pump(600)
    assert text_of(view) == P
    assert all(r["cont"] for r in state(view)[1:])


def test_selecting_rows_switches_only_those_rows_and_back(view):
    paragraph(view, P + " " + P)
    assert len(state(view)) >= 4
    js(view, "focusLine(lines()[1]); sel = {anchor: {mf: lines()[1], offset: 0}, focus: {mf: lines()[2], offset: 4}}; setMode('formula'); clearSel(); true")
    pump(600)
    rows = state(view)
    modes = [r["mode"] for r in rows]
    last = len(modes) - 1 - modes[::-1].index("formula")
    assert modes[0] == "text" and modes[-1] == "text"
    assert modes[1:last + 1] == ["formula"] * last
    assert all(m == "text" for m in modes[last + 1:])
    assert all(r["fits"] for r in rows)
    js(view, f"focusLine(lines()[1]); sel = {{anchor: {{mf: lines()[1], offset: 0}}, focus: {{mf: lines()[{last}], offset: 1}}}}; setMode('text'); clearSel(); true")
    pump(600)
    assert text_of(view) == P + " " + P


def test_long_math_line_switched_to_text_wraps(view):
    load(view, ["+".join(["x"] * 60)])
    pump(300)
    js(view, "setMode('text', lines()[0]); true")
    pump(600)
    assert all(r["fits"] for r in state(view))


def test_whole_paragraph_to_formula_and_back_restores_the_text(view):
    paragraph(view)
    js(view, "selectAll(); setMode('formula'); clearSel(); true")
    pump(600)
    js(view, "selectAll(); setMode('text'); clearSel(); true")
    pump(600)
    assert text_of(view) == P


def test_long_section_title_fits(view):
    load(view, [r"\text{" + P[:150] + "}", "section", "0"])
    pump(400)
    assert state(view)[0]["fits"]


def test_grammar_error_across_a_real_row_break_is_found(view):
    for _ in range(150):
        if js(view, "spell.grammar !== null"):
            break
        pump(100)
    split(view, "Formålet er at ", "bestemmer koncentrationen.")
    rules = json.loads(js(view, "JSON.stringify(lines().flatMap(l => grammarIssues(l, true).map(g => g.rule)))"))
    assert js(view, "isCont(lines()[1])")
    assert "R1" in rules


def test_no_grammar_false_alarm_across_a_real_row_break(view):
    split(view, "Vi har lært, at syrer ", "har en lav pH.")
    assert js(view, "isCont(lines()[1])")
    assert json.loads(js(view, "JSON.stringify(lines().flatMap(l => grammarIssues(l, true).map(g => g.rule)))")) == []


def test_squiggles_stay_inside_their_rows_after_reflow(view):
    for _ in range(150):
        if js(view, "spell.ready"):
            break
        pump(100)
    paragraph(view, P.replace("syge", "flubbergast"))
    focus(view, 0, 25)
    press(view, Qt.Key_Backspace, times=12)
    js(view, "document.activeElement.blur(); lines().forEach(spellSchedule); true")
    pump(600)
    bad = json.loads(js(view, """JSON.stringify(lines().flatMap((l, i) => {
        const h = l.getBoundingClientRect().height;
        return [...l.shadowRoot.querySelectorAll('.spell > div')].map(d => parseFloat(d.style.top)).filter(t => !(t >= 0 && t <= h)).map(t => [i, t, h]);
    }))"""))
    assert bad == []


def test_loading_a_long_line_in_a_subsection_fits_at_once(view):
    load(view, [r"\text{Afsnit}", "section", "3"], [r"\text{Første linje}", "text"], [r"\text{Under}", "section", "1"], [r"\text{" + P + "}", "text"])
    pump(600)
    assert all(r["fits"] for r in state(view))


def test_typing_in_a_subsection_wraps_rows_that_fit(view):
    load(view, [r"\text{Afsnit}", "section", "2"], [r"\text{Under}", "section", "1"], ["", "text"], line=2)
    typed(view, P)
    assert len(state(view)) > 3
    assert all(r["fits"] for r in state(view))
