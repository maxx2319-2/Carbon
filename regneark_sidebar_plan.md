# Plan: context sidebar on the right of the Regneark tab

A Maple-style context panel. It looks at the line the caret is in and offers actions for it: isolate for a variable, simplify, round, convert units, plot. Clicking an action inserts a **new line below with the function call** and runs the sheet.

Read `CLAUDE.md` first. In short: explain before editing, edit only after the user says "do it", no comments in code, UI text in Danish, and run all tests headless in `.venv` (`QT_QPA_PLATFORM=offscreen`). Files in `tests/` may be edited freely.

## Decisions already made by the user

| Question | Decision |
|---|---|
| Where | A **Qt widget** mirroring the existing left `Sidebar` class in `src/gui.py`, not HTML inside `regneark.html` |
| What a click does | Inserts a **new line below** containing the call, e.g. `Løs(F = m·a, Variabel = m)`, then runs. Not a bare result. |
| What it acts on | The **line with the caret**. No partial selections in v1. |
| Actions in v1 | **Equations:** Løs / Isoler for (a variable). **Expressions:** Simplificer and Afrund. **Units:** Konvertér. **Plot.** No calculus (no Differentiér or Integrér). |

## How the pieces connect today

- **Tab layout:** `src/gui.py`, around line 4180–4445. This is a `QGridLayout`:
  - left `Sidebar` at `(0, 0, 3, 1)`
  - `bar` at `(0, 1)`
  - `tab_strip` at `(1, 1)`
  - `interpreter_stack` at `(2, 0, 1, 2)`, with `setContentsMargins(sidebar.handle.width(), 0, 0, 0)` and `sidebar.raise_()`. The left sidebar overlays the stack.
- **`Sidebar` class:** `src/gui.py:3159`. It takes a static list of `(label, callable | QWidget)`; a QWidget item becomes a `Dropdown(label, widget)`. The layout is `panel` then `handle`, so the collapse arrow sits on the right edge. The width animates via `maximumWidth` up to `SIDEBAR_WIDTH`.
- **One tab = one `QWebEngineView`:** `new_interpreter_tab()` at about `gui.py:4455`. Each tab has its own `_InterpreterBridge` registered as `bridge` on a `QWebChannel`. Signals are filtered with `if view is self.interpreter_view` so only the current tab updates the UI (see `modeChanged`, `styleChanged`).
- **`_InterpreterBridge`:** `gui.py:1099`. The pattern for JS → Python is a `@Slot` that emits a `Signal`. Examples: `setStyle` → `styleChanged`, `reportMode` → `modeChanged`.
- **Python → JS:** `self.interpreter_view.page().runJavaScript(f"insertLatex({json.dumps(latex)})")`, as in the `insert` helper next to the left sidebar.
- **regneark.html helpers:**
  - `sendStyle(mf)` at about line 1497, called from the `selection-change` listener in `setupField`, about line 663. This is the hook for reporting the caret line.
  - `newLine(after, raw, mode, size)` at about line 690. Inserts a line after another one.
  - `run()` at about line 1054. Runs the whole sheet.
  - `latexOf(mf)` / `rawOf(mf)` at about line 253. The clean LaTeX of a line, with highlight colours stripped.
  - `modeOf(mf)` is `math | text | formula | section | picture`. `isOut(el)` is true for result rows.
  - `lastField` is the last focused code line, used by `insertLatex`.
- **Tutorial:** `gui.py:3324` uses `regneark.findChild(Sidebar)`, and `open_sidebar(page)` uses `page.findChild(Sidebar)`. **A second `Sidebar` on the page makes these ambiguous.** Store an explicit reference to the left sidebar, e.g. `self.regneark_sidebar`, and use that.

## Interpreter facts that shape the actions

- **Equations in a math line:** `name = expr` is an assignment. Anything else with `=`, like `x^2+3x=5`, fails with "kan ikke bruges som variabelnavn" (interpreter around `:1115`). So students write equations either in a **formula-mode line** (`data-mode=formula`, which is not calculated) or inside `Løs(...)`. **Formula lines are the main target for "Isoler for".**
- **`Løs` can't choose a variable today.** At `interpreter.py:464`, it accepts `(ligning)` or `(ligning, Interval = (a, b))` and solves for **all** free symbols. Isolating needs a new `Variabel = m` argument.
- **Sheet variables are substituted into `Løs`.** If `m` already has a value, solving for `m` is impossible. `prep_sympy(expr, units, skip=...)` and `sympy_units(text, skip)` already support a `skip` set; custom functions use it at about `:1111`. **Skip the chosen variable.** Also check how plain-number (non-quantity) variables reach `Løs`. `sympy_units` only adds quantity-type variables to `names`, so find where plain numbers are substituted and skip the chosen variable there too.
- **Simplificer(udtryk):** `interpreter.py:579`. Works with units.
- **Round(x, decimaler)** already exists (help text at about `:340`). Use it for "Afrund". Check that it works on quantities with units; if it doesn't, that's a small separate fix.
- **EnhedKonvertering(størrelse, ny enhed | SI):** `interpreter.py:826`.
- **Plot(f1, f2, ..., Interval = (a, b)):** `interpreter.py:591`. The variable is always `x` (`skip=("x",)` at about `:635`). Enable Plot only when the only free symbol is `x` (ignoring sheet variables and units). For an equation, plot both sides: `Plot(lhs, rhs)`.

## Design

### 1. JS reports the caret line (`regneark.html`)

Add `sendContext(mf)` next to `sendStyle`, called from the same `selection-change` listener and from `focusin`. Send:

```
bridge.reportContext(latexOf(mf), modeOf(mf), isOut(mf))
```

For a result row (`isOut`), send its owner code line instead, or send `isOut = true` and let Python decide. **Debounce** the call (about 150 ms), because selection-change fires on every keystroke.

Add a JS entry point for Python to call:

```
function addLineBelow(latex) { const mf = newLine(lastField ?? first, latex); focusLine(mf); record(); run(); }
```

Check against `newLine`'s real return value and `record()`; Enter already does something similar, so copy that.

### 2. Bridge (`_InterpreterBridge`)

- `contextChanged = Signal(str, str, bool)`
- `@Slot(str, str, bool) reportContext(latex, mode, out)` → emit.
- In `new_interpreter_tab`, connect with the usual filter: `bridge.contextChanged.connect(lambda l, m, o: self.show_context(l, m, o) if view is self.interpreter_view else None)`.
- On tab switch, ask the new tab to resend, or clear the panel.

### 3. Classify the line (pure Python, easy to unit test)

A plain function, e.g. `line_context(latex, mode) -> (kind, data)`, using `Latex_to_calc`:

| kind | When | Data |
|---|---|---|
| `none` | text, section or picture line, an empty line, or a line that is a function call like `Løs(...)` | — |
| `equation` | formula-mode line with `=`, or a math line with `=` whose left side is not a plain identifier | `lhs`, `rhs`, `variables` (sorted free symbols, without constants, units or function names) |
| `assignment` | math line `name = expr` | `name` |
| `expression` | math line without `=` | `expr`, `variables` |

To find variables, parse with the interpreter's `safe_parse` or `prep_sympy` (units on, so `[m]` doesn't become symbols) and take `free_symbols` minus the unit dimension symbols. **Don't** use a regex on the LaTeX.

### 4. The right sidebar widget

- Generalise `Sidebar` with a `side="left" | "right"` parameter: for `"right"`, add `handle` before `panel` and flip the arrow pixmaps. Or make a small subclass. Keep the existing look (`SIDEBAR`, `button_style`, `Dropdown`, `SIDEBAR_WIDTH`).
- Content is **dynamic**, so give it one container widget with sections (Danish labels) that `show_context` shows, hides or fills:
  - **Ligning:** a combo box of variables plus a button "Isolér" → `\mathrm{Løs}\left(<eq>,\:Variabel=<v>\right)`. A button "Løs" → `Løs(<eq>)`. A button "Plot begge sider" → `Plot(<lhs>, <rhs>)` when only `x` is free.
  - **Udtryk:** "Simplificér" → `Simplificer(<expr>)`. "Afrund" with a decimal spin box → `Round(<expr>, n)`.
  - **Enheder:** a unit `QLineEdit` plus "Konvertér", and a button "SI" → `EnhedKonvertering(<expr>, <unit>)`.
  - **Plot:** "Plot" → `Plot(<expr>)` when only `x` is free.
  - For `assignment`, use the **variable name** as `<expr>`, e.g. `Round(v, 2)`, because that's what the student means.
  - For `none`, show the hint "Placér markøren i en matematiklinje".
- Write the inserted lines as LaTeX the editor already produces, so `highlight()` colours them, e.g. `Løs\left(...\right)` and `\:` for spaces. Check by typing the same call by hand and comparing `latexOf`.

### 5. Layout

- Add the right sidebar at grid `(0, 2, 3, 1)`, change `interpreter_stack` to `(2, 0, 1, 3)`, set its right content margin to the right handle's width, and call `raise_()` on it.
- `layout.setColumnStretch(1, 1)` stays.
- Add the new sidebar's animation to the list at about `gui.py:3425` (`[s.anim for s in self.main.findChildren(Sidebar)]` already finds it if it is a `Sidebar`).
- Fix the tutorial and `open_sidebar` references (see above).

### 6. Interpreter: `Løs(..., Variabel = v)`

- Accept 1–3 args: the equation, plus optional `Interval = (a, b)` and `Variabel = v`, in any order. Reject unknown named args with `error_text["Løs"]`.
- With `Variabel`, call `prep_sympy(args[0], units=True, skip={v})` (and skip `v` in the plain-number substitution), then `sympy.solve(expr, Symbol(v))`. Output like the existing single-variable case.
- Update `error_text["Løs"]` and `help_text["Løs"]` (Danish), e.g.:
  - error: `"Løs(ligning, evt Variabel = x, evt Interval = (start, slut))"`
  - help: `"Løs(ligning, Variabel = x, Interval = (start, slut))\nLøser en ligning. Variabel er valgfri og bestemmer hvilken variabel der isoleres. Interval er valgfrit og finder alle løsninger i intervallet numerisk.\nEks: Løs(F = m·a, Variabel = m) "`
- Add `Variabel` to `ARGS.Løs` in `regneark.html` (about line 175–190) for autocomplete.

## Order of work and how to verify

1. **`Løs` with `Variabel`** → tests in `tests/test_interpreter.py`: `Løs(F=m*a, Variabel=m)` gives `F/a`; it still works when `m` has a value in the sheet; `Interval` still works; a bad named argument gives the Danish usage text.
2. **`line_context`** → parametrised unit tests: formula equation, math assignment, expression with units, `Løs(...)` line, text line, empty line.
3. **JS `reportContext` and `addLineBelow`** → headless editor test like `tests/test_regneark_editor.py`: moving the caret emits the context, and `addLineBelow` adds exactly one line below the caret line and runs.
4. **Sidebar widget and layout** → a headless test: the right sidebar exists on the Regneark page; it collapses and expands; the tutorial still points at the **left** sidebar.
5. **End to end** → a headless test: put `F = m\cdot a` in a formula line, put the caret there, choose `m`, click "Isolér", and check that a new line `Løs(..., Variabel = m)` appears with the result `F/a`. Do the same for Afrund, Konvertér (`3[km]` → `m`), Simplificér and Plot.
6. Run the full related suites before and after, and compare the **sets** of failing tests, not only the counts. Some tests already fail on `main`.

## Known gotchas

- **`rdkit` isn't installed in `.venv`**, and `src/iupac.py` imports it, so `import gui` crashes there. Install it (`.venv/bin/pip install rdkit`) or add it to `requirements.txt` before any GUI test.
- `selection-change` fires a lot. Debounce, and don't call Python on every keystroke.
- Only the **current** tab should drive the panel (use the same `view is self.interpreter_view` filter as the other signals).
- `Plot` and `Løs` behave differently with units: `Løs` with an `Interval` refuses units. Show actions anyway and let the interpreter's Danish error explain, unless that becomes confusing.
- Result rows (`isOut`) are read-only. Never insert into them; `lastField` should always be a code line.
