import pytest

import gui
import interpreter


def ev(*lines):
    return str(list(interpreter.EV().ev("\n".join(lines)).values())[-1])


def test_sum_without_bounds_becomes_sum_call():
    assert gui.Latex_to_calc(r"\sum\left(x\right)") == "Sum(x)"


def test_sum_with_bounds_is_unchanged():
    assert gui.Latex_to_calc(r"\sum_{k=1}^{4}\left(k\right)") == "summation(k, (k, 1, 4))"


@pytest.mark.parametrize("lines, expected", [
    (["Sum({2, 4, 6})"], "12.0"),
    (["x = {2, 4, 6}", "Sum(x)"], "12.0"),
    (["Sum(1, 2, 3)"], "6.0"),
    (["a = {3[m], 400[cm]}", "Sum(a)"], "7.0 m"),
])
def test_sum_of_list(lines, expected):
    assert ev(*lines) == expected


def test_typed_sum_of_list_variable():
    lines = [r"x=\left\lbrace2,4,6\right\rbrace", r"\sum\left(x\right)"]
    assert ev(*(gui.Latex_to_calc(l) for l in lines)) == "12.0"
