import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MPLBACKEND", "agg")

import json

import pytest

import gui
import interpreter


def last(*lines):
    return str(list(interpreter.EV().ev("\n".join(lines)).values())[-1])


@pytest.mark.parametrize("line, expected", [
    ("{3, 4}[m]", "{3.0, 4.0}[m]"),
    ("{3[m], 4[m]}", "{3.0, 4.0}[m]"),
    ("{3[m], 400[cm]}", "{3.0, 4.0}[m]"),
    ("{3, 4}[km]", "{3.0, 4.0}[km]"),
    ("{1, 2}", "{1.0, 2.0}"),
])
def test_both_ways_to_write_a_vector_with_unit(line, expected):
    assert last(line) == expected


@pytest.mark.parametrize("lines, expected", [
    (["a = {3, 4}[m]", "b = {1, 2}[m]", "a + b"], "{4.0, 6.0}[m]"),
    (["a = {3, 4}[m]", "b = {100, 200}[cm]", "a - b"], "{2.0, 2.0}[m]"),
    (["a = {3, 4}[m]", "Abs(a)"], "5.0 m"),
    (["a = {3, 4}[m]", "b = {1, 2}[N]", "a*b"], "11.0 J"),
    (["a = {1, 0, 0}[m]", "b = {0, 1, 0}[N]", "a×b"], "{0.0, 0.0, 1.0}[J]"),
    (["a = {3, 4}[m]", "a/2[s]"], "{1.5, 2.0}[m/s]"),
    (["a = {3, 4}[m]", "-a"], "{-3.0, -4.0}[m]"),
    (["a = {3, 4}[m]", "EnhedsVektor(a)"], "{0.6, 0.8}"),
    (["a = {3, 4}[m]", "TværVektor(a)"], "{-4.0, 3.0}[m]"),
    (["a = {3, 4}[m]", "b = {1, 0}[s]", "Projektion(a, b)"], "{3.0, 0.0}[m]"),
    (["a = {3, 0}[m]", "b = {0, 2}[s]", "VinkelVektor(a, b)"], "90.0"),
    (["a = {3, 0}[m]", "b = {0, 2}[m]", "Det(a, b)"], "6.0 m^2"),
])
def test_vector_math_keeps_units(lines, expected):
    assert last(*lines) == expected


def test_scalar_with_unit_times_vector():
    out = list(interpreter.EV().ev("a = {3, 4}[m]\n2[s]*a").values())[-1]
    assert out.cordinates == [6.0, 8.0]
    assert out.unit.dimension == {"L": 1.0, "T": 1.0}


@pytest.mark.parametrize("lines, error", [
    (["{3[m], 4[s]}"], "Error: alle koordinater i en vektor skal have samme enhed"),
    (["a = {3, 4}[m]", "b = {1, 2}[s]", "a + b"], "Error: vektorerne skal have samme enhed"),
    (["a = {3, 4}[m]", "b = {1, 2}[s]", "Plot(a, b)"], "Error: vektorerne har ikke samme enhed"),
])
def test_mismatched_units_give_errors(lines, error):
    assert last(*lines) == error


def test_vector_variable_with_unit_works_in_regression():
    fig = list(interpreter.EV().ev("t = {1, 2, 3}[s]\nLinReg(t, {2, 4, 6}[m])").values())[-1]
    assert fig.axes[0].get_xlabel() == "x [s]"


def test_vector_plot_has_units_on_axes_and_converts():
    fig = list(interpreter.EV().ev("a = {3, 4}[m]\nb = {100, -200}[cm]\nPlot(a, b)").values())[-1]
    ax = fig.axes[0]
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("x [m]", "y [m]")
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["{3.0, 4.0}", "{1.0, -2.0}"]


def test_vector_plot_without_units_has_plain_axis_labels():
    ax = list(interpreter.EV().ev("a = {3, 4}\nPlot(a)").values())[-1].axes[0]
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("x", "y")


def rows(*latex):
    return json.loads(gui._InterpreterBridge.evaluate(None, json.dumps(list(latex))))


def test_unit_is_shown_after_the_parenthesis():
    out = rows(r"\vec{v}=\left\lbrace3,4\right\rbrace\lbrack m\rbrack")
    assert out[1][1].endswith(r"\end{pmatrix}\ \mathrm{m}")
    assert json.loads(out[-1][1])[0].endswith(r"\end{pmatrix}\ \mathrm{m}")


def test_vector_without_unit_looks_like_before():
    out = rows(r"\vec{w}=\left\lbrace1,2\right\rbrace")
    assert out[1][1] == r"\Rightarrow\:\begin{pmatrix}\mathrm{1.0}\\\mathrm{2.0}\end{pmatrix}"
