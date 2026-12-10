import pytest
import interpreter


@pytest.mark.parametrize("calc, mode, expected", [
    ("F=m*a",         "formula", ("equation", ["F", "a", "m"])),
    ("v=5[m/s]",      "math",    ("assignment", "v")),
    ("v=5[m/s]",      "formula", ("equation", ["v"])),
    ("x^2+3*x=5",     "math",    ("equation", ["x"])),
    ("3[km]+x",       "math",    ("expression", ["x"])),
    ("Sin(x)*t",      "math",    ("expression", ["t", "x"])),
    ("Sin(x)+Cos(x)", "math",    ("expression", ["x"])),
    ("Løs(x=2)",      "math",    ("none", None)),
    ("Plot(x^2)",     "math",    ("none", None)),
    ("f(x)=x^2",      "math",    ("none", None)),
    ("hej med dig",   "text",    ("none", None)),
    ("",              "math",    ("none", None)),
    ("   ",           "formula", ("none", None)),
    ("x^2+ +",        "math",    ("none", None)),
    ("y^2+x=",        "formula", ("none", None)),
    ("x=",            "math",    ("none", None)),
    ("=",             "math",    ("none", None)),
    ("(",             "math",    ("none", None)),
    ("[m]",           "math",    ("none", None)),
    ("x[",            "math",    ("none", None)),
    ("1/0",           "math",    ("expression", [])),
    ("x=y=z",         "math",    ("assignment", "x")),
    ("x=",            "formula", ("none", None)),
    ("=",             "formula", ("none", None)),
    ("(",             "formula", ("none", None)),
    ("[m]",           "formula", ("none", None)),
    ("x[",            "formula", ("none", None)),
    ("1/0",           "formula", ("expression", [])),
    ("x=y=z",         "formula", ("none", None)),
    ("123sqrt()",     "math",    ("none", None)),
    ("123sqrt()",     "formula", ("none", None)),
    ("sqrt()=2",      "formula", ("none", None)),
])
def test_line_context(calc, mode, expected):
    assert interpreter.line_context(calc, mode) == expected
