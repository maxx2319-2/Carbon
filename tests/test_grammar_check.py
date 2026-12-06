import json
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from test_regneark_editor import CMD, js, press, pump, view
from test_regneark_modes import load

CORPUS = (Path(__file__).parent / "grammar" / "corpus.js").read_text(encoding="utf-8")


@pytest.fixture
def sheet(view):
    for _ in range(150):
        if js(view, "spell.grammar !== null"):
            break
        pump(100)
    js(view, "spell.skipped.clear(); true")
    return view


def text_line(view, text):
    load(view, [r"\text{" + text + "}", "text"])
    js(view, "document.activeElement.blur(); true")
    pump(300)


def written(view):
    return js(view, "spellChars(lines()[0]).map(c => c ?? '').join('')")


def issues(view):
    return json.loads(js(view, "JSON.stringify(grammarIssues(lines()[0], true).map(g => g.rule))"))


def blue(view):
    return js(view, "lines()[0].shadowRoot.querySelectorAll('.spell > .grammar').length")


def pick(view, label):
    js(view, f"[...spellMenu.children].find(c => c.className === {json.dumps(label)} || c.textContent === {json.dumps(label)}).dispatchEvent(new MouseEvent('mousedown', {{ bubbles: true, cancelable: true }})); true")
    pump(300)


def test_corpus_has_no_false_alarms_and_catches_the_errors(sheet):
    report = json.loads(js(sheet, "(() => {" + CORPUS + """
        const chars = line => line.split(/(\\$[^$]+\\$)/).flatMap(part => /^\\$.+\\$$/.test(part) ? [null] : [...part]);
        const shown = cs => cs.map(c => c ?? "▪").join("");
        const alarms = [...GOOD, ...HELD_OUT].filter(line => grammar.check(chars(line), spell.grammar).length);
        const missed = [], wrong = [];
        for (const [line, rule, want] of BAD) {
            const cs = chars(line), hit = grammar.check(cs, spell.grammar).find(i => i.rule === rule);
            if (!hit) { missed.push(line); continue; }
            const out = [...cs];
            out.splice(hit.fix.start, hit.fix.end - hit.fix.start, ...hit.fix.text);
            if (want && shown(out) !== shown(chars(want))) wrong.push(line);
        }
        return JSON.stringify({ alarms, missed, wrong, total: GOOD.length + HELD_OUT.length + BAD.length });
    })()"""))
    assert report["total"] > 300
    assert report["alarms"] == []
    assert report["missed"] == ["Hvis man ikke kender massen man kan ikke beregne stofmængden."]
    assert report["wrong"] == []


def test_a_grammar_error_gets_a_blue_line(sheet):
    text_line(sheet, "Det er vigtigt at spiser sundt.")
    assert issues(sheet) == ["R1"]
    assert blue(sheet) == 1
    assert js(sheet, "lines()[0].shadowRoot.querySelectorAll('.spell > div:not(.grammar)').length") == 0


def test_correct_text_math_lines_and_english_get_no_blue_line(sheet):
    for text in ["Det er vigtigt at spise sundt.", "I can see the graph"]:
        text_line(sheet, text)
        assert issues(sheet) == []
        assert blue(sheet) == 0
    load(sheet, ["x+1"])
    assert issues(sheet) == []


@pytest.mark.parametrize("before, after", [
    ("Det er vigtigt at spiser sundt.", "Det er vigtigt at spise sundt."),
    ("Hvis det regner bliver jeg hjemme.", "Hvis det regner, bliver jeg hjemme."),
    ("Derfor vi kan se det.", "Derfor kan vi se det."),
    ("Det er rigtigt .", "Det er rigtigt."),
    ("Reaktionen er exoterm", "Reaktionen er exoterm."),
])
def test_picking_the_fix_corrects_the_text(sheet, before, after):
    text_line(sheet, before)
    js(sheet, "openGrammarMenu(lines()[0], grammarIssues(lines()[0], true)[0], 10, 10); true")
    pick(sheet, "fix")
    assert written(sheet) == after
    assert issues(sheet) == []


def test_ignore_removes_the_blue_line(sheet):
    text_line(sheet, "Det er vigtigt at spiser sundt.")
    js(sheet, "openGrammarMenu(lines()[0], grammarIssues(lines()[0], true)[0], 10, 10); true")
    assert "navneform" in js(sheet, "spellMenu.querySelector('.note').textContent")
    pick(sheet, "Ignorer")
    assert issues(sheet) == []
    assert blue(sheet) == 0
    assert written(sheet) == "Det er vigtigt at spiser sundt."


def test_context_menu_on_the_blue_line_opens_the_grammar_menu(sheet):
    text_line(sheet, "Det er vigtigt at spiser sundt.")
    box = json.loads(js(sheet, "JSON.stringify(lines()[0].shadowRoot.querySelector('.spell > .grammar').getBoundingClientRect())"))
    x, y = box["x"] + box["width"] / 2, box["y"] - 6
    js(sheet, f"lines()[0].dispatchEvent(new MouseEvent('contextmenu', {{ clientX: {x}, clientY: {y}, bubbles: true, composed: true, cancelable: true }})); true")
    assert js(sheet, "spellMenu.style.display") == "block"
    assert "navneform" in js(sheet, "spellMenu.querySelector('.note').textContent")
    assert js(sheet, "spellMenu.querySelector('.fix').textContent") == "spise"
    js(sheet, "closeSpellMenu(); true")


DANISH = "Hvis vi ser på det område ville vi se det. Æbler, Øl og Ålborg er søde, Maß"


def shown(view):
    return js(view, "lines().map(l => l.shadowRoot.querySelector('.ML__content').textContent).join('')")


def type_text(view, text):
    press(view, Qt.Key_2, CMD)
    QTest.keyClicks(view.focusProxy(), text)
    pump(300)


def letters_intact(view):
    return js(view, "lines().every(l => !spellChars(l).includes(null))")


def test_danish_letters_survive_undo(sheet):
    load(sheet, [""])
    type_text(sheet, DANISH)
    js(sheet, "record(); true")
    QTest.keyClicks(sheet.focusProxy(), "x")
    pump(200)
    js(sheet, "record(); true")
    press(sheet, Qt.Key_Z, CMD)
    pump(300)
    assert shown(sheet) == DANISH
    assert letters_intact(sheet)


def test_danish_letters_survive_save_and_reopen(sheet):
    load(sheet, [""])
    type_text(sheet, DANISH)
    rows = js(sheet, "JSON.stringify(getSheet())")
    assert "\\aa" not in rows
    load(sheet, ["x"])
    js(sheet, f"setSheet({rows}); true")
    pump(300)
    assert shown(sheet) == DANISH
    assert letters_intact(sheet)


def test_danish_letters_survive_joining_lines(sheet):
    load(sheet, [""])
    type_text(sheet, "Vi ser på det")
    QTest.keyClick(sheet.focusProxy(), Qt.Key_Return)
    pump(200)
    QTest.keyClicks(sheet.focusProxy(), "område er stort")
    pump(200)
    js(sheet, "lines()[1].position = 0; true")
    QTest.keyClick(sheet.focusProxy(), Qt.Key_Backspace)
    pump(300)
    assert js(sheet, "lines().length") == 1
    assert shown(sheet) == "Vi ser på detområde er stort"
    assert letters_intact(sheet)


def test_old_files_with_latex_letters_are_read_as_whole_words(sheet):
    load(sheet, ["x"])
    load(sheet, [r"\text{Hvis vi ser p\aa det omr\aa de ville vi se det.}", "text"])
    js(sheet, "document.activeElement.blur(); true")
    pump(300)
    assert letters_intact(sheet)
    assert "område" in js(sheet, "spellWords(lines()[0]).map(w => w.text).join(' ')")
    assert issues(sheet) == ["K1"]
    js(sheet, "openGrammarMenu(lines()[0], grammarIssues(lines()[0], true)[0], 10, 10); true")
    assert js(sheet, "spellMenu.querySelector('.fix').textContent") == "område, ville"
    js(sheet, "closeSpellMenu(); true")


def test_missing_period_waits_until_the_caret_leaves_the_line(sheet):
    load(sheet, [""])
    press(sheet, Qt.Key_2, CMD)
    QTest.keyClicks(sheet.focusProxy(), "Reaktionen er exoterm")
    pump(300)
    assert blue(sheet) == 0
    js(sheet, "lines()[0].position = 0; true")
    pump(300)
    assert blue(sheet) == 0
    js(sheet, "lines()[0].blur(); true")
    pump(300)
    assert blue(sheet) == 1
    assert issues(sheet) == ["P1"]
