import sys
from unittest import mock

try:
    import rdkit
except ImportError:
    sys.modules["rdkit"] = mock.MagicMock()
    sys.modules["rdkit.Chem"] = mock.MagicMock()

from PySide6.QtTest import QTest

from test_regneark_editor import view, js, pump, sheet
import gui
import interpreter


def run(latex):
    return str(interpreter.EV().ev(gui.Latex_to_calc(latex))[0])


def test_mathnormal_is_removed():
    assert run(r"x=\mathnormal{2}\mathnormal{\cdot}\mathnormal{\frac{3}{4}}") == "1.5"


def test_unit_vector_still_uses_mathnormal():
    assert "EnhedsVektor" in gui.Latex_to_calc(r"\vec{\mathnormal{e}}_{\vec{a}}")


def test_typing_after_inserted_constant_evaluates(view):
    sheet(view, "")
    QTest.keyClicks(view.focusProxy(), "w=")
    pump(300)
    js(view, 'insertLatex("\\\\mathit{c}"); true')
    pump(300)
    QTest.keyClicks(view.focusProxy(), "*3300")
    pump(800)
    sent = js(view, "paragraphOf(lines()[0]).map(latexOf).reduce(joinLatex)")
    assert r"\mathnormal" in sent
    assert run(sent) == "989315111400.0 m/s"
