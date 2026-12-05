import json
from test_regneark_editor import view, js, pump, sheet
from gui import calc_to_latex

PATCH = """
strip = function (latex) {
    for (const [cmd, args] of [["\\\\textcolor", 2], ["\\\\colorbox", 2], ["\\\\mathbf", 1], ["\\\\bm", 1], ["\\\\mathrm", 1]]) {
        let i;
        while ((i = latex.indexOf(cmd + "{")) !== -1) {
            let j = i + cmd.length;
            for (let a = 1; a < args; a++) j = groupEnd(latex, j);
            const end = groupEnd(latex, j);
            const inner = latex.slice(j + 1, end - 1);
            latex = latex.slice(0, i) + (cmd === "\\\\colorbox" ? "\\\\text{" + inner + "}" : inner) + latex.slice(end);
        }
    }
    return latex;
}; true
"""


def paste_output(view):
    out = calc_to_latex("Eks: Afstem(H2 + O2 -> H2O) ")
    sheet(view, "")
    js(view, f"window.o = new MathfieldElement(); document.body.append(o); o.value = {json.dumps(out)}; true")
    pump()
    copied = js(view, "o.getValue(5, o.lastOffset, 'latex')")
    js(view, f"lines()[0].focus(); lines()[0].insert({json.dumps(copied)}); lines()[0].dispatchEvent(new InputEvent('input')); true")
    pump()
    return js(view, "lines()[0].value")


def test_bug(view):
    assert "textcolor" not in paste_output(view)


def test_fix(view):
    js(view, PATCH)
    value = paste_output(view)
    print("FIXED", value)
    assert value.startswith("\\textcolor{#06ffa5}{\\mathbf{Afstem}}")
