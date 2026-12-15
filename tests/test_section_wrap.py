import json

import pytest
from PySide6.QtCore import Qt

from test_regneark_editor import js, press, pump
from test_regneark_modes import load
from test_wrap_audit import P, clip, focus, loaded_cleanly, state, text_of, view

TITLE = [r"\text{" + P + "}", "section", "1"]
BODY = [r"\text{Brødtekst}", "text"]
AFTER = ["x", "math"]


def title_rows(view, row=0):
    return int(js(view, f"titleOf(lines()[{row}]).length"))


def depths(view):
    return json.loads(js(view, "JSON.stringify(lines().map(depthOf))"))


def headers(view):
    return js(view, "lines().filter(l => modeOf(l) === 'section' && !isTitleCont(l)).length")


def test_typing_a_long_section_title_wraps_it(view):
    load(view, [r"\text{Afsnit}", "section", "1"], BODY)
    js(view, "lines()[0].position = lines()[0].lastOffset; true")
    words = P.split(" ")[:30]
    for word in words:
        js(view, f"(m => {{ m.mode = 'text'; m.executeCommand(['typedText', {json.dumps(' ' + word)}]); }})(document.activeElement); true")
        pump(100)
    pump(600)
    n = title_rows(view)
    assert n > 1
    assert all(r["mode"] == "section" and r["fits"] for r in state(view)[:n])
    assert headers(view) == 1
    assert js(view, f"lines().slice(1, {n}).every(l => l.classList.contains('title-cont'))")
    assert js(view, f"document.activeElement === lines()[{n - 1}] && lines()[{n - 1}].position === lines()[{n - 1}].lastOffset")
    assert text_of(view).split("\n")[0] == "Afsnit " + " ".join(words)
    assert [row[2:] for row in sheet_of(view)] == [["section", "1"], ["text"]]


def test_a_loaded_long_title_is_one_header_with_its_body(view):
    load(view, TITLE, BODY, AFTER)
    pump(600)
    n = title_rows(view)
    assert n > 1
    assert headers(view) == 1
    assert depths(view) == [0] * n + [1, 0]
    assert all(r["fits"] for r in state(view))
    assert js(view, "lines()[1].getBoundingClientRect().top - lines()[0].getBoundingClientRect().bottom") < 1
    sheet = json.loads(js(view, "JSON.stringify(getSheet())"))
    assert [row[2:] for row in sheet] == [["section", "1"], ["text"], []]
    assert text_of(view).split("\n")[0] == P
    loaded_cleanly(view)


@pytest.mark.parametrize("folded", [False, True])
def test_collapsing_keeps_the_whole_title_visible(view, folded):
    load(view, TITLE[:2] + ["1" + (" collapsed" if folded else "")], BODY, AFTER)
    pump(600)
    n = title_rows(view)
    flags = lambda: json.loads(js(view, "JSON.stringify(lines().map(l => l.classList.contains('folded')))"))
    assert flags() == [False] * n + [folded, False]
    js(view, "toggleSection(lines()[0]); true")
    pump(200)
    assert flags() == [False] * n + [not folded, False]
    assert json.loads(js(view, "JSON.stringify(getSheet()[0])"))[3] == "1" + ("" if folded else " collapsed")


def sheet_of(view):
    return json.loads(js(view, "JSON.stringify(getSheet())"))


def enter_in_title(view, folded=False):
    load(view, TITLE[:2] + ["1" + (" collapsed" if folded else "")], BODY, AFTER)
    pump(600)
    focus(view, 0, 5)
    press(view, Qt.Key_Return)
    pump(400)


@pytest.mark.parametrize("folded", [False, True])
def test_enter_in_a_title_starts_a_new_title_row(view, folded):
    enter_in_title(view, folded)
    n = title_rows(view)
    assert headers(view) == 1
    assert text_of(view).split("\n")[:2] == [P[:5], P[5:]]
    assert js(view, f"document.activeElement === lines()[1] && lines()[1].position === 0 && isTitleCont(lines()[1])")
    assert depths(view) == [0] * n + [1, 0]
    assert all(r["fits"] for r in state(view))
    assert json.loads(js(view, "JSON.stringify(lines().map(l => l.classList.contains('folded')))")) == [False] * n + [folded, False]
    assert [row[2:] for row in sheet_of(view)] == [["section", "2" + (" collapsed" if folded else "")], ["section", "0", "line"], ["text"], []]


def test_a_title_with_a_new_row_survives_save_and_load(view):
    enter_in_title(view)
    sheet, text = sheet_of(view), text_of(view)
    js(view, f"setSheet({json.dumps(sheet)}); true")
    pump(600)
    assert headers(view) == 1
    assert text_of(view) == text
    assert sheet_of(view) == sheet
    loaded_cleanly(view)


def test_backspace_at_the_start_of_a_new_title_row_joins_it_back(view):
    enter_in_title(view)
    press(view, Qt.Key_Backspace)
    pump(400)
    assert headers(view) == 1
    assert text_of(view).split("\n")[0] == P
    assert [row[2:] for row in sheet_of(view)] == [["section", "1"], ["text"], []]


def test_delete_before_a_new_title_row_joins_it_back(view):
    enter_in_title(view)
    focus(view, 0, 5)
    press(view, Qt.Key_Delete)
    pump(400)
    assert headers(view) == 1
    assert text_of(view).split("\n")[0] == P


def test_undo_of_enter_in_a_title(view):
    enter_in_title(view)
    js(view, "undo(); true")
    pump(400)
    assert headers(view) == 1
    assert text_of(view).split("\n")[0] == P
    assert [row[2:] for row in sheet_of(view)] == [["section", "1"], ["text"], []]


def test_copy_and_paste_of_a_title_with_a_new_row(view):
    enter_in_title(view)
    sheet = sheet_of(view)
    js(view, "selectAll(); true")
    data = clip(view, "copy")
    load(view, ["", "math"])
    clip(view, "paste", data)
    pump(400)
    assert headers(view) == 1
    assert sheet_of(view) == sheet


def test_backspace_cannot_delete_the_last_line_in_a_section(view):
    load(view, [r"\text{Afsnit}", "section", "1"], ["", "math"], AFTER)
    focus(view, 1, 0)
    press(view, Qt.Key_Backspace)
    pump(300)
    assert depths(view) == [0, 1, 0]
    assert js(view, "document.activeElement === lines()[0]")
    focus(view, 1, 0)
    press(view, Qt.Key_Backspace)
    pump(300)
    assert depths(view) == [0, 1, 0]


def test_deleting_the_whole_body_leaves_an_empty_line_in_the_section(view):
    load(view, TITLE, BODY, AFTER)
    pump(600)
    n = title_rows(view)
    js(view, f"focusLine(lines()[{n}]); sel = {{anchor: {{mf: lines()[{n - 1}], offset: lines()[{n - 1}].lastOffset}}, focus: {{mf: lines()[{n}], offset: lines()[{n}].lastOffset}}}}; paint(); true")
    press(view, Qt.Key_Backspace)
    pump(400)
    assert headers(view) == 1
    assert depths(view) == [0] * n + [1, 0]
    assert js(view, f"rawOf(lines()[{n}])") == ""
    assert text_of(view).split("\n")[0] == P


def test_opening_an_empty_section_adds_a_line_under_its_title(view):
    load(view, [r"\text{Afsnit}", "section", "0"], AFTER)
    pump(400)
    assert depths(view) == [0, 1, 0]
    assert [row[2:] for row in sheet_of(view)] == [["section", "1"], [], []]
    loaded_cleanly(view)


def test_a_section_with_only_a_subsection_gets_no_extra_line(view):
    load(view, [r"\text{Afsnit}", "section", "2"], [r"\text{Under}", "section", "1"], BODY)
    pump(400)
    assert depths(view) == [0, 1, 2]
    loaded_cleanly(view)


def test_backspace_at_the_start_of_a_title_row_joins_it(view):
    load(view, TITLE, BODY, AFTER)
    pump(600)
    cut_at = len(js(view, "spellChars(lines()[0]).join('')"))
    focus(view, 1, 0)
    press(view, Qt.Key_Backspace)
    pump(400)
    assert headers(view) == 1
    assert text_of(view).split("\n")[0] == P[:cut_at - 1] + P[cut_at:]
    assert all(r["fits"] for r in state(view))


def test_delete_at_the_end_of_a_title_row_joins_the_next_row(view):
    load(view, TITLE, BODY, AFTER)
    pump(600)
    cut_at = len(js(view, "spellChars(lines()[0]).join('')"))
    focus(view, 0, int(js(view, "lines()[0].lastOffset")))
    press(view, Qt.Key_Delete)
    pump(400)
    assert headers(view) == 1
    assert text_of(view).split("\n")[0] == P[:cut_at] + P[cut_at + 1:]


@pytest.mark.parametrize("folded", [False, True])
def test_backspace_at_the_start_of_a_wrapped_title_removes_the_whole_title(view, folded):
    load(view, TITLE[:2] + ["1" + (" collapsed" if folded else "")], BODY, AFTER)
    pump(600)
    focus(view, 0, 0)
    press(view, Qt.Key_Backspace)
    pump(300)
    assert headers(view) == 0
    assert js(view, "lines().every(l => modeOf(l) !== 'section')")
    assert js(view, "lines().length") == (1 if folded else 2)


def test_undo_and_redo_of_a_wrapping_title(view):
    load(view, [r"\text{Afsnit}", "section", "1"], BODY, AFTER)
    js(view, "lines()[0].position = lines()[0].lastOffset; true")
    js(view, f"(m => {{ m.mode = 'text'; m.executeCommand(['typedText', {json.dumps(' ' + P)}]); }})(document.activeElement); true")
    pump(600)
    wrapped = state(view)
    assert title_rows(view) > 1
    js(view, "undo(); true")
    pump(400)
    assert title_rows(view) == 1 and depths(view) == [0, 1, 0]
    js(view, "redo(); true")
    pump(400)
    assert state(view) == wrapped and headers(view) == 1


def test_a_wrapped_subsection_title_stays_in_its_section(view):
    load(view, [r"\text{Afsnit}", "section", "3"], TITLE, BODY, AFTER)
    pump(600)
    n = title_rows(view, 1)
    assert n > 1
    assert depths(view) == [0] + [1] * n + [2, 1]
    assert headers(view) == 2
    sheet = json.loads(js(view, "JSON.stringify(getSheet())"))
    assert [row[2:] for row in sheet] == [["section", "3"], ["section", "1"], ["text"], []]
    loaded_cleanly(view)


def test_adding_a_section_from_a_title_row_keeps_the_title_whole(view):
    load(view, TITLE, BODY, AFTER)
    pump(600)
    n = title_rows(view)
    focus(view, 1, 3)
    js(view, "addSection(); true")
    pump(300)
    assert headers(view) == 2
    assert js(view, f"paragraphOf(lines()[2]).length") == n
    assert text_of(view).split("\n")[2] == P


def test_copy_and_paste_of_a_section_with_a_wrapped_title(view):
    load(view, TITLE, BODY, AFTER)
    pump(600)
    sheet = js(view, "JSON.stringify(getSheet())")
    js(view, "selectAll(); true")
    data = clip(view, "copy")
    assert data["text"].count("\n") == 2
    load(view, ["", "math"])
    clip(view, "paste", data)
    pump(400)
    assert headers(view) == 1
    assert title_rows(view) > 1
    assert js(view, "JSON.stringify(getSheet())") == sheet
