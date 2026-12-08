import json
import re

from PySide6.QtCore import Qt

from test_wrap_audit import view, js, press, pump, load, focus

BROKEN = re.compile(r"\\(pi|cdot|alpha)[a-zA-Z]")


def raws(view):
    return json.loads(js(view, "JSON.stringify(lines().map(l => strip(l.value)))"))


def test_enter_then_backspace_after_a_command(view):
    load(view, [r"2\pi r"])
    focus(view, 0, 2)
    press(view, Qt.Key_Return)
    press(view, Qt.Key_Backspace)
    assert len(raws(view)) == 1 and not BROKEN.search(raws(view)[0]), raws(view)


def test_enter_then_delete_after_a_command(view):
    load(view, [r"2\pi r"])
    focus(view, 0, 2)
    press(view, Qt.Key_Return)
    focus(view, 0, 2)
    press(view, Qt.Key_Delete)
    assert len(raws(view)) == 1 and not BROKEN.search(raws(view)[0]), raws(view)


def test_backspace_joins_a_line_ending_in_an_operator(view):
    load(view, [r"a\cdot"], ["b"])
    focus(view, 1, 0)
    press(view, Qt.Key_Backspace)
    assert len(raws(view)) == 1 and not BROKEN.search(raws(view)[0]), raws(view)


def test_deleting_a_selection_across_lines(view):
    load(view, [r"2\pi x"], ["yr"])
    js(view, "sel = {anchor: {mf: lines()[0], offset: 2}, focus: {mf: lines()[1], offset: 1}}; deleteSel(); record(); true")
    pump(300)
    assert len(raws(view)) == 1 and not BROKEN.search(raws(view)[0]), raws(view)


def test_pasting_lines_next_to_a_command(view):
    load(view, [r"2\pi r"])
    focus(view, 0, 2)
    js(view, r"""(() => {
        const mf = lines()[0], dt = new DataTransfer(), rows = [["x"], ["\\alpha"]];
        dt.setData("text/plain", "x\n\\alpha");
        dt.setData("text/html", `<pre data-carbon-lines="${JSON.stringify(rows).replace(/&/g, "&amp;").replace(/"/g, "&quot;")}">x</pre>`);
        mf.dispatchEvent(new ClipboardEvent("paste", {clipboardData: dt, bubbles: true, cancelable: true}));
        return true;
    })()""")
    pump(300)
    assert not [r for r in raws(view) if BROKEN.search(r)], raws(view)
