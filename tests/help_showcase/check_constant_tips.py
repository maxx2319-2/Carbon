import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QPushButton

app = QApplication(sys.argv)
import gui

print("parser module:", os.path.basename(gui.parser.__file__))
items = [
    ("π", r"\pi", "Pi"), ("e", r"\exponentialE", "Eulers tal"), ("∞", r"\infty", "Uendelig"),
    ("c", r"\mathit{c}", "Lyshastighed"), ("g", r"\mathit{g}", "Tyngdeacceleration"),
    ("G", r"\mathit{G}", "Gravitationskonstant"), ("h", r"\mathit{h}", "Plancks konstant"),
    ("q<sub>e</sub>", r"\mathit{e}", "Elementarladning"), ("k<sub>B</sub>", r"\mathit{k}_{B}", "Boltzmanns konstant"),
    ("N<sub>A</sub>", r"\mathit{N}_{A}", "Avogadros tal"), ("R", r"\mathit{R}", "Gaskonstant"),
    ("F", r"\mathit{F}", "Faradays konstant"), ("ε<sub>0</sub>", r"\mathit{\epsilon}_{0}", "Vakuumpermittivitet"),
    ("μ<sub>0</sub>", r"\mathit{\mu}_{0}", "Vakuumpermeabilitet"), ("σ", r"\mathit{\sigma}", "Stefan-Boltzmanns konstant"),
    ("m<sub>e</sub>", r"\mathit{m}_{e}", "Elektronmasse"), ("m<sub>p</sub>", r"\mathit{m}_{p}", "Protonmasse"),
    ("K<sub>w</sub>", r"\mathit{K}_{w}", "Vandets ionprodukt"), ("V<sub>m</sub>", r"\mathit{V}_{m}", "Molarvolumen"),
]
grid = gui.symbol_grid([(label, latex, gui.constant_tip(name, latex)) for label, latex, name in items], lambda _: None, 5)
buttons = grid.findChildren(QPushButton)
print(f"{len(buttons)} buttons, {sum(bool(b.toolTip()) for b in buttons)} with tooltip")
for button in buttons:
    print("  ", button.toolTip())
plain = gui.symbol_grid([("a+b", "#?+#?")], lambda _: None)
print("group without tooltips:", repr(plain.findChildren(QPushButton)[0].toolTip()))
