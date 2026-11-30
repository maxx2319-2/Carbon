import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"

from PySide6.QtWidgets import QApplication, QPushButton

app = QApplication(sys.argv)
import gui

cases = [
    ("udbytteprocent", ["4[g]", "5[l]"]),
    ("dna_peptid", ["XYZ"]),
    ("h3o", ["abc"]),
    ("mængdeberegning", ["5[g]", "", "", "", "", ""]),
    ("unit", ["10[km/t]", "m/s"]),
    ("mutation", ["ATG", "ATGG"]),
]
for key, values in cases:
    body = gui.PANELS[key].build()
    fields = [w for w in body.findChildren(gui.QWidget) if isinstance(w, gui.MathInput) or (isinstance(w, gui.PlainField) and not w.isReadOnly())]
    for field, value in zip(fields, values):
        field.setText(gui.help_latex(value) if isinstance(field, gui.MathInput) else value)
    next(b for b in body.findChildren(QPushButton) if b.text() == "Beregn").click()
    out = [f.text() for f in body.findChildren(gui.PlainField) if f.isReadOnly()] + [o.text() for o in body.findChildren(gui.MathOutput)] + [o.toPlainText() for o in body.findChildren(gui.TextOutput)]
    print(f"{key:16} {values} -> {' | '.join(o.replace(chr(10), '; ') for o in out if o)[:120]}", flush=True)
