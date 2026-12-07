import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
import sympy

import gui
import interpreter
from quantity import quantity


def last(*lines):
    return list(interpreter.EV().ev("\n".join(lines)).values())[-1]


def q(text):
    number, _, unit = text.partition(" ")
    return quantity.create_quantity(float(number), unit)


@pytest.mark.parametrize("lines, expected", [
    (["Simplificer(3[m] + 2[m])"], "5 m"),
    (["Simplificer(2[m] * 3[m])"], "6 m^2"),
    (["v = 3[m/s]", "Simplificer(v * 2[s])"], "6 m"),
    (["integrate(9.82[m/s^2], (t, 0, 5[s]))"], "49.1 m/s"),
    (["integrate(9.82[m/s^2] * t, (t, 0[s], 5[s]))"], "122.75 m"),
    (["v = 3[m/s]", "integrate(v, (t, 0, 4[s]))"], "12 m"),
    (["v = 3[m/s]", "limit(v + h, h, 0)"], "3 m/s"),
    (["a = 2[m]", "summation(a, (k, 1, 4))"], "8 m"),
])
def test_units_come_out_right(lines, expected):
    assert last(*lines) == q(expected)


@pytest.mark.parametrize("lines", [
    ["Simplificer(3[m] + 2[s])"],
    ["integrate(3[m] + 2[s], x)"],
])
def test_mixed_units_give_error(lines):
    assert last(*lines) == "Error: Enhederne passer ikke sammen"


def test_symbolic_result_keeps_unit():
    r = last("v = 3[m/s]", "integrate(v*x, x)")
    assert isinstance(r, quantity) and sympy.simplify(r.value - sympy.Rational(3, 2) * sympy.Symbol("x")**2) == 0
    assert r.dimension == {"L": 1.0, "T": -1.0}


def test_unitless_still_gives_sympy():
    assert last("integrate(x, (x, 0, 2))") == 2


def test_vector_variable_still_gives_error():
    assert last("b = {1, 2}", "limit(b + h, h, 0)") == "Error: b skal være et tal for at kunne bruges her"

