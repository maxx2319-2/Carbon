import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json
import math
from types import SimpleNamespace

import pytest

import gui
import interpreter
import utils
from quantity import quantity


MATH = SimpleNamespace(**{k: getattr(math, k) for k in dir(math) if not k.startswith("_")}, E=math.e, PI=math.pi)


def last(*lines):
    return list(interpreter.EV().ev("\n".join(lines)).values())[-1]


def run(f, x):
    return eval(f["js"], {"__builtins__": {}, "Math": MATH, "x": x})


@pytest.mark.parametrize("lines, x_unit, y_unit, x, y", [
    (["Plot(𝑔*x, Interval = (0[s], 5[s]))"], "s", "m/s", 1, 9.82),
    (["v = 5[m/s]", "Plot(v + 𝑔*x, Interval = (0[s], 5[s]))"], "s", "m/s", 1, 14.82),
    (["Plot(𝑔*x, Interval = (0[min], 2[min]))"], "min", "m/s", 1, 9.82 * 60),
    (["Plot(x*2[m], Interval = (0, 5))"], None, "m", 1, 2),
    (["Plot(x^2, Interval = (0, 5))"], None, None, 2, 4),
])
def test_axis_units_and_plain_number_function(lines, x_unit, y_unit, x, y):
    out = last(*lines)
    assert isinstance(out, utils.FunctionPlot), out
    assert out.x_unit == x_unit
    assert out.y_unit == y_unit
    assert run(out.functions[0], x) == pytest.approx(y)


def test_interval_numbers_are_in_x_unit():
    out = last("Plot(𝑔*x, Interval = (0[min], 2[min]))")
    assert (out.start, out.end) == (0, 2)


def test_interval_end_is_converted_to_start_unit():
    out = last("Plot(x^2, Interval = (0[s], 2[min]))")
    assert out.x_unit == "s"
    assert out.start == 0
    assert out.end == pytest.approx(120)


def test_interval_can_come_before_the_function():
    out = last("Plot(Interval = (0[s], 5[s]), 𝑔*x)")
    assert isinstance(out, utils.FunctionPlot), out
    assert out.y_unit == "m/s"


def test_users_own_x_variable_is_not_plugged_in():
    out = last("x = 3[m]", "Plot(𝑔*x, Interval = (0[s], 5[s]))")
    assert isinstance(out, utils.FunctionPlot), out
    assert out.y_unit == "m/s"
    assert run(out.functions[0], 1) == pytest.approx(9.82)


def test_same_kind_of_unit_is_drawn_in_first_functions_unit():
    out = last("Plot(x*1[m], x*1[km], Interval = (0, 1))")
    assert out.y_unit == "m"
    assert run(out.functions[1], 1) == pytest.approx(1000)


def test_y_unit_survives_when_middle_of_interval_is_infinite():
    assert last("Plot(1[m]/x, Interval = (-1, 1))").y_unit == "m"


@pytest.mark.parametrize("line, label", [
    ("Plot(9.82[m/s^2]*x, Interval = (0[s], 5[s]))", "9.82 x"),
    ("Plot(x^2/3)", r"\frac{x^{2}}{3}"),
])
def test_legend_keeps_decimals_and_users_fractions(line, label):
    assert last(line).functions[0]["label"] == label


@pytest.mark.parametrize("line", ["Simplificer(4[J]*[s]*2)", "Simplificer(4[J]* [s]* 2)", "Simplificer(4[J][s]*2)"])
def test_bare_unit_after_star_is_multiplied_not_power(line):
    assert last(line) == quantity.create_quantity(8.0, "J*s")


def test_own_function_with_bare_unit_plots():
    out = last("f(x) = 4[J]*[s]*x", "Plot(f(x))")
    assert isinstance(out, utils.FunctionPlot), out
    assert out.y_unit == "J*s"


@pytest.mark.parametrize("line, x_unit, y_unit, start, end, x, y", [
    ("Plot(9.82[m/s^2]*x[s])", "s", "m/s", -10, 10, 1, 9.82),
    ("Plot(9.82[m/s^2]*x[s], Interval = (0, 5))", "s", "m/s", 0, 5, 1, 9.82),
    ("Plot(9.82[m/s^2]*x[s], Interval = (0[min], 2[min]))", "min", "m/s", 0, 2, 1, 9.82 * 60),
    ("Plot(x[s]*2[m/s], x[min]*1[m/s])", "s", "m", -10, 10, 1, 2),
])
def test_x_unit_written_on_x_in_function(line, x_unit, y_unit, start, end, x, y):
    out = last(line)
    assert isinstance(out, utils.FunctionPlot), out
    assert (out.x_unit, out.y_unit) == (x_unit, y_unit)
    assert (out.start, out.end) == (start, end)
    assert run(out.functions[0], x) == pytest.approx(y)


def test_x_unit_in_function_and_interval_must_match():
    assert last("Plot(x[s]*2[m/s], Interval = (0[m], 5[m]))") == "Error: x har ikke samme enhed overalt"


def test_x_unit_given_when_calling_own_function():
    out = last("f(x) = 2[m/s]*x", "Plot(f(x[s]))")
    assert (out.x_unit, out.y_unit) == ("s", "m")


def test_no_interval_still_works_without_units():
    out = last("Plot(x^2)")
    assert isinstance(out, utils.FunctionPlot), out
    assert (out.x_unit, out.y_unit) == (None, None)
    assert (out.start, out.end) == (-10, 10)


def test_functions_with_different_units_give_error():
    assert last("Plot(x*1[m], x*1[s], Interval = (0, 1))") == "Error: Funktionerne har ikke samme enhed"


def test_mixed_units_inside_function_give_error():
    assert last("Plot(3[s] + x, Interval = (0[m], 1[m]))") == "Error: Enhederne passer ikke sammen"


def test_interval_ends_with_different_units_give_plot_usage():
    assert last("Plot(x^2, Interval = (0[s], 5[m]))").startswith("Error: Plot(")


def test_reversed_interval_with_units_gives_plot_usage():
    assert last("Plot(x^2, Interval = (5[s], 0[s]))").startswith("Error: Plot(")


def plot_row(latex):
    rows = json.loads(gui._InterpreterBridge.evaluate(None, json.dumps([latex])))
    return json.loads(next(r for r in rows if r[0] == "plot")[1])


def test_gui_sends_units_to_canvas():
    data = plot_row(r"\mathrm{Plot}\left(2\lbrack m/s^2\rbrack\cdot x,Interval=\left(0\lbrack s\rbrack,5\lbrack s\rbrack\right)\right)")
    assert data["xUnit"] == "s"
    assert data["yUnit"] == "m/s"


def test_gui_sends_no_units_for_plain_plot():
    data = plot_row(r"\mathrm{Plot}\left(x^2\right)")
    assert data.get("xUnit") is None
    assert data.get("yUnit") is None
