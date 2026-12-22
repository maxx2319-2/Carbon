import json

from test_regneark_editor import js, pump, view
from test_regneark_modes import load

WHITE = "rgb(255, 255, 255)"
GREY = "rgb(133, 133, 133)"


def number_colours(view):
    return json.loads(js(view, "JSON.stringify(lines().map(mf => getComputedStyle(mf, '::before').color))"))


def test_only_math_and_section_numbers_are_white(view):
    load(view, ["1+1"], [r"\text{hej}", "text"], ["x^2", "formula"], [r"\text{Afsnit}", "section"])
    assert number_colours(view) == [WHITE, GREY, GREY, WHITE]


def test_number_turns_white_when_line_becomes_math(view):
    load(view, [r"\text{hej}", "text"])
    assert number_colours(view) == [GREY]
    js(view, "setMode('math', lines()[0]); true")
    pump()
    assert number_colours(view) == [WHITE]
