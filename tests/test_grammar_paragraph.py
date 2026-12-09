import json
from pathlib import Path

from PySide6.QtCore import QEventLoop, QTimer

from test_wrap_audit import view, js, pump, text_of, state, focus

CORPUS = (Path(__file__).parent / "grammar" / "corpus.js").read_text(encoding="utf-8")


def js_long(view, code, ms=180000):
    out, loop = [], QEventLoop()
    view.page().runJavaScript(code, 0, lambda r: (out.append(r), loop.quit()))
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    assert out, "timed out"
    return out[0]


def rows(view, *texts):
    sheet = [["code", "\\text{" + texts[0] + "}", "text"]] + [["code", "\\text{" + t + "}", "text", "", "wrap"] for t in texts[1:]]
    js(view, f"setSheet({json.dumps(sheet)}); document.activeElement.blur(); true")
    pump(400)


def rules(view):
    return json.loads(js(view, "JSON.stringify([...new Map(lines().flatMap(l => grammarIssues(l, true)).map(g => [g.rule + g.from, g.rule])).values()])"))


def pick_fix(view, row):
    js(view, f"openGrammarMenu(lines()[{row}], grammarIssues(lines()[{row}], true)[0], 10, 10); [...spellMenu.children].find(c => c.className === 'fix').dispatchEvent(new MouseEvent('mousedown', {{ bubbles: true, cancelable: true }})); true")
    pump(800)


def test_corpus_gives_the_same_result_wherever_a_sentence_wraps(view):
    report = json.loads(js_long(view, "(() => {" + CORPUS + r"""
        const latex = line => line.split(/(\$[^$]+\$)/).filter(p => p).map(p => /^\$.+\$$/.test(p) ? p.slice(1, -1) : "\\text{" + p.replace(/[%&#{}]/g, "\\$&").replace(/(?<= ) /g, "\\;") + "}").join("");
        setSheet([["code", "", "text"], ["code", "", "text", "", "wrap"]]);
        document.activeElement.blur();
        const [r0, r1] = lines();
        const found = () => [...new Map([r0, r1].flatMap(r => grammarIssues(r, true)).map(g => [g.rule + g.from + ":" + g.to, g.rule])).values()].sort().join(",");
        const check = (a, b) => { setLine(r0, latex(a)); setLine(r1, b ? latex(b) : ""); return found(); };
        const splits = line => [...line.matchAll(/ /g)].map(m => [line.slice(0, m.index + 1), line.slice(m.index + 1)]).filter(([a]) => (a.match(/\$/g) ?? []).length % 2 === 0);
        const differ = [];
        let cases = 0;
        for (const line of [...GOOD, ...HELD_OUT, ...BAD.map(b => b[0])]) {
            const whole = check(line, "");
            for (const [a, b] of splits(line)) { cases++; const got = check(a, b); if (got !== whole) differ.push(`${a}⏎${b}: ${whole || "-"} → ${got || "-"}`); }
        }
        return JSON.stringify({cases, differ});
    })()"""))
    assert report["cases"] > 1500
    assert report["differ"] == [], f"{len(report['differ'])}/{report['cases']}: " + "\n".join(report["differ"][:15])


def test_issue_across_the_break_is_drawn_on_both_rows(view):
    rows(view, "Han spiste og ", "og drak vand.")
    js(view, "lines().forEach(spellSchedule); true")
    pump(400)
    counts = json.loads(js(view, "JSON.stringify(lines().map(l => l.shadowRoot.querySelectorAll('.spell > .grammar').length))"))
    assert rules(view) == ["R9"]
    assert counts[0] >= 1 and counts[1] >= 1


def test_fix_inside_one_row(view):
    rows(view, "Det er godt. ", "det er fint.")
    assert rules(view) == ["R10"]
    pick_fix(view, 1)
    assert text_of(view) == "Det er godt. Det er fint."
    assert rules(view) == []


def test_fix_across_the_break(view):
    rows(view, "Han spiste og ", "og drak vand.")
    pick_fix(view, 1)
    assert text_of(view) == "Han spiste og drak vand."
    assert all(r["fits"] for r in state(view))
    assert rules(view) == []


def test_period_hint_waits_while_the_caret_is_in_the_paragraph(view):
    rows(view, "Vi har fundet resultatet og vi ", "kan se at det virker")
    focus(view, 0, 3)
    assert "P1" not in json.loads(js(view, "JSON.stringify(grammarIssues(lines()[1]).map(g => g.rule))"))
    js(view, "document.activeElement.blur(); true")
    pump(200)
    assert "P1" in json.loads(js(view, "JSON.stringify(grammarIssues(lines()[1]).map(g => g.rule))"))
