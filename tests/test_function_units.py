import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json

import pytest
import sympy

import gui
import interpreter
import utils
from quantity import quantity


def last(*lines):
    return list(interpreter.EV().ev("\n".join(lines)).values())[-1]


def rows(*latex):
    return json.loads(gui._InterpreterBridge.evaluate(None, json.dumps(list(latex))))


def test_unit_in_exponent_of_own_function_gives_unit_error():
    assert last("f(x) = 4[s]*1.23^(x[J])", "Plot(f(x))") == "Error: Enhederne passer ikke sammen"


def test_own_function_with_unit_plots_with_y_unit():
    out = last("g(x) = 4[s]*1.23^x", "Plot(g(x))")
    assert isinstance(out, utils.FunctionPlot), out
    assert out.y_unit == "s"


def test_own_function_uses_variable_with_unit():
    out = last("v = 2[m/s]", "h(t) = v*t", "Plot(h(x), Interval = (0[s], 3[s]))")
    assert isinstance(out, utils.FunctionPlot), out
    assert (out.x_unit, out.y_unit) == ("s", "m")


def test_solve_with_own_function_with_units():
    assert last("v = 2[m/s]", "h(t) = v*t", "Løs(h(t) = 6[m])") == [quantity.create_quantity(3.0, "s")]


@pytest.mark.parametrize("lines, expected", [
    (["k(x) = x^2", "k(3)"], "9.0"),
    (["v = 2[m/s]", "h(t) = v*t", "h(3[s])"], "6.0 m"),
])
def test_own_functions_still_calculate_numbers(lines, expected):
    assert str(last(*lines)) == expected


def test_number_times_decimal_power_gets_a_dot():
    x = sympy.Symbol("x")
    assert gui.sympy_to_latex(4 * sympy.Float(1.23) ** x) == r"4 \cdot {1.23}^{x}"


def test_plain_number_times_letter_gets_no_dot():
    x = sympy.Symbol("x")
    assert gui.sympy_to_latex(3 * x) == "3 x"


def test_definition_line_shows_the_dot():
    out = rows(r"f\left(x\right)=4\lbrack s\rbrack\cdot1.23^{x}")
    assert r"4 \cdot {1.23}^{x}" in out[1][1]


def test_sidebar_shows_units_as_written_not_dimension_letters():
    defs = json.loads(rows(r"E\left(m\right)=m\cdot9.82\lbrack J\rbrack")[-1][1])
    assert defs == [r"E\left(m\right)=9.82 J m"]
