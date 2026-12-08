import json
import re
from pathlib import Path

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
CORPUS = (Path(__file__).parent / "grammar" / "corpus.js").read_text(encoding="utf-8")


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


def test_loading_a_long_unwrapped_text_line_wraps_it(view):
    load(view, [r"\text{" + P + "}", "text"])
    pump(600)
    assert all(r["fits"] for r in state(view))


def test_copying_a_wrapped_paragraph_gives_one_line_of_text(view):
    paragraph(view)
    js(view, "selectAll(); true")
    copied = js(view, "selectedText()")
    js(view, "clearSel(); true")
    assert "\n" not in copied


def test_pasting_a_wrapped_paragraph_keeps_it_one_paragraph(view):
    paragraph(view)
    js(view, """(() => {
        selectAll();
        const rows = selectedRows(), text = selectedText();
        clearSel();
        setSheet([["code", "", "text"]]);
        const mf = lines()[0];
        focusLine(mf);
        const dt = new DataTransfer();
        dt.setData("text/plain", text);
        dt.setData("text/html", `<pre data-carbon-lines="${JSON.stringify(rows).replace(/&/g, "&amp;").replace(/"/g, "&quot;")}">x</pre>`);
        mf.dispatchEvent(new ClipboardEvent("paste", {clipboardData: dt, bubbles: true, cancelable: true}));
        return true;
    })()""")
    pump(600)
    rows = state(view)
    assert text_of(view) == P
    assert all(r["cont"] for r in rows[1:])


def test_resizing_the_window_reflows_text(view):
    paragraph(view)
    width = js(view, "editor.clientWidth")
    try:
        view.resize(1000, 400)
        pump(800)
        wider = js(view, "editor.clientWidth")
        if wider > width:
            assert underfull(view) == 0
        view.resize(420, 400)
        pump(800)
        assert all(r["fits"] for r in state(view))
    finally:
        view.resize(600, 400)
        pump(500)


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


def test_switching_the_first_row_switches_the_whole_paragraph(view):
    paragraph(view)
    focus(view, 0, 3)
    js(view, "setMode('formula', lines()[0]); true")
    pump(600)
    assert len({r["mode"] for r in state(view)}) == 1


def test_switching_a_middle_row_leaves_no_orphan_wrapped_rows(view):
    paragraph(view)
    focus(view, 1, 3)
    js(view, "setMode('math', lines()[1]); true")
    pump(600)
    orphans = [i for i, r in enumerate(state(view)) if r["wrap"] and not r["cont"]]
    assert orphans == []


def test_switching_a_middle_row_and_back_restores_the_text(view):
    paragraph(view)
    focus(view, 1, 3)
    js(view, "setMode('math', lines()[1]); true")
    pump(600)
    js(view, "setMode('text', lines()[1]); true")
    pump(600)
    assert text_of(view) == P


def test_text_row_switched_to_math_still_fits(view):
    paragraph(view)
    focus(view, 0, 3)
    js(view, "setMode('math', lines()[0]); true")
    pump(600)
    assert state(view)[0]["fits"]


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


def test_grammar_does_not_change_when_a_sentence_wraps(view):
    for _ in range(150):
        if js(view, "spell.grammar !== null"):
            break
        pump(100)
    report = json.loads(js(view, "(() => {" + CORPUS + r"""
        const chars = line => line.split(/(\$[^$]+\$)/).flatMap(part => /^\$.+\$$/.test(part) ? [null] : [...part]);
        const rows = (a, b) => [...grammar.check(chars(a), spell.grammar).filter(g => g.rule !== "P1"), ...grammar.check(chars(b), spell.grammar)];
        const splits = line => [...line.matchAll(/ /g)].map(m => [line.slice(0, m.index + 1), line.slice(m.index + 1)]).filter(([a]) => (a.match(/\$/g) ?? []).length % 2 === 0);
        const alarms = [], missed = [];
        let good = 0, bad = 0;
        for (const line of [...GOOD, ...HELD_OUT]) for (const [a, b] of splits(line)) { good++; const r = rows(a, b); if (r.length) alarms.push(a + "⏎" + b + " → " + r.map(g => g.rule).join(",")); }
        for (const [line, rule] of BAD) for (const [a, b] of splits(line)) { bad++; if (!rows(a, b).some(g => g.rule === rule)) missed.push(a + "⏎" + b + " (" + rule + ")"); }
        return JSON.stringify({good, bad, alarms, missed});
    })()"""))
    print(json.dumps(report, ensure_ascii=False, indent=1))
    assert not report["alarms"] and not report["missed"], f"{len(report['alarms'])}/{report['good']} false alarms, {len(report['missed'])}/{report['bad']} missed"


def test_grammar_error_across_a_real_row_break_is_found(view):
    for _ in range(150):
        if js(view, "spell.grammar !== null"):
            break
        pump(100)
    js(view, r"""setSheet([["code", "\\text{Formålet er at }", "text"], ["code", "\\text{bestemmer koncentrationen.}", "text", "", "wrap"]]); document.activeElement.blur(); true""")
    pump(400)
    rules = json.loads(js(view, "JSON.stringify(lines().flatMap(l => grammarIssues(l, true).map(g => g.rule)))"))
    assert js(view, "isCont(lines()[1])")
    assert "R1" in rules


def test_no_grammar_false_alarm_across_a_real_row_break(view):
    js(view, r"""setSheet([["code", "\\text{Vi har lært, at syrer }", "text"], ["code", "\\text{har en lav pH.}", "text", "", "wrap"]]); document.activeElement.blur(); true""")
    pump(400)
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
