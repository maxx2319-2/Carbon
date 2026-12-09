import os

os.environ.setdefault("MPLBACKEND", "agg")

import pytest

import interpreter


def last(*lines):
    return list(interpreter.EV().ev("\n".join(lines)).values())[-1]


def labels(fig):
    ax = fig.axes[0]
    return ax.get_xlabel(), ax.get_ylabel(), ax.get_legend().get_texts()[0].get_text().split("\n")


@pytest.mark.parametrize("lines, x_label, y_label, wanted", [
    (["Regression(a*x^2 + b, {0,1,2,3}[s], {1,5.9,20.6,45.1}[m])"], "x [s]", "y [m]", ["$a = 4.9$ m/s^2", "$b = 1$ m"]),
    (["LinReg({1[s], 2[s], 3[s]}, {2[m], 4[m], 6[m]})"], "x [s]", "y [m]", ["$a = 2$ m/s"]),
    (["PropReg({1,2,3}[s], {2,4,6}[m])"], "x [s]", "y [m]", ["$a = 2$ m/s"]),
    (["t = {1, 2, 3}", "LinReg(t[s], {2, 4, 6}[m])"], "x [s]", "y [m]", ["$a = 2$ m/s"]),
    (["LinReg({1, 2, 3}[min], {2, 4, 6}[m])"], "x [s]", "y [m]", ["$a = 0.03333$ m/s"]),
])
def test_axes_and_coefficient_units(lines, x_label, y_label, wanted):
    x, y, legend = labels(last(*lines))
    assert (x, y) == (x_label, y_label)
    for line in wanted:
        assert line in legend


@pytest.mark.parametrize("line, param, unit", [
    ("Regression(c*Exp(k*x), {0,1,2,3}[s], {2,2.7,3.6,4.9}[m])", "k", "1/s"),
    ("Regression(c*Exp(k*x), {0,1,2,3}[s], {2,2.7,3.6,4.9}[m])", "c", "m"),
    ("KvadReg({0,1,2,3}[s], {0,4.9,19.6,44.1}[m])", "a", "m/s^2"),
    ("KvadReg({0,1,2,3}[s], {0,4.9,19.6,44.1}[m])", "b", "m/s"),
    ("LogistReg({0,2,4,6,8}[s], {1,4.5,8.3,9.7,9.96}[m])", "b", "1/s"),
    ("LogistReg({0,2,4,6,8}[s], {1,4.5,8.3,9.7,9.96}[m])", "c", "m"),
    ("HarmReg({0,1,2,3,4,5,6,7}[s], {0,0.84,0.91,0.14,-0.76,-0.96,-0.28,0.66}[m])", "b", "1/s"),
])
def test_coefficient_unit_from_dimensional_analysis(line, param, unit):
    legend = labels(last(line))[2]
    row = next(l for l in legend if l.startswith(f"${param} = "))
    assert row.endswith(f"$ {unit}")


def test_expreg_base_has_no_unit():
    legend = labels(last("ExpReg({0,1,2,3}[s], {2,2.7,3.6,4.9}[m])"))[2]
    assert next(l for l in legend if l.startswith("$b = ")).endswith("$ ")
    assert next(l for l in legend if l.startswith("$a = ")).endswith("$ m")


def test_rmse_has_y_unit():
    legend = labels(last("LinReg({1,2,3}[s], {2,4,6.1}[m])"))[2]
    assert legend[-1].endswith(" m")


def test_unknown_coefficient_units_give_error():
    assert last("Regression(a*b*x, {1,2,3}[s], {2,4,6}[m])") == "Error: Kan ikke bestemme enheden for a og b"


def test_impossible_formula_gives_unit_error():
    assert last("Regression(a + x, {1,2,3}[s], {2,4,6}[m])") == "Error: Enhederne passer ikke sammen"


@pytest.mark.parametrize("line, name", [
    ("LinReg({1[s], 2[m], 3[s]}, {2, 4, 6})", "x"),
    ("LinReg({1, 2, 3}, {2[m], 4[s], 6[m]})", "y"),
])
def test_mixed_units_in_a_list_give_error(line, name):
    assert last(line) == f"Error: Alle {name}-værdier skal have samme enhed"


def test_without_units_looks_like_before():
    x, y, legend = labels(last("LinReg({1, 2, 3}, {2, 4, 6.1})"))
    assert (x, y) == ("x", "y")
    assert legend[0] == "$y = 2.05 x - 0.06667$"


def test_without_units_undetermined_formula_still_fits():
    x, y, legend = labels(last("Regression(a*b*x, {1,2,3}, {2,4,6})"))
    assert legend[0].startswith("$y = ")
