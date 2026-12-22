from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QToolButton

from test_interpreter_shortcuts import calls, window
from test_stress_window import isolated_settings, settle


def ctrl_scroll(w, delta):
    target = w.interpreter_view.focusProxy()
    pos = QPointF(300, 300)
    event = QWheelEvent(pos, QPointF(target.mapToGlobal(pos.toPoint())), QPoint(), QPoint(0, delta), Qt.NoButton, Qt.ControlModifier, Qt.NoScrollPhase, False)
    QApplication.sendEvent(target, event)
    settle(400)


def type_zoom(w, text):
    w.zoom_box.selectAll()
    QTest.keyClicks(w.zoom_box, text)
    QTest.keyClick(w.zoom_box, Qt.Key_Return)
    settle(400)


def zoom_buttons(w):
    buttons = {b.text(): b for b in w.zoom_box.parentWidget().findChildren(QToolButton, options=Qt.FindDirectChildrenOnly)}
    return buttons["−"], buttons["+"]


def click(btn):
    QTest.mouseClick(btn, Qt.LeftButton)
    settle(300)


def test_sits_right_before_indsaet(window):
    group = window.zoom_box.parentWidget()
    bar = group.parentWidget()
    insert_btn = next(b for b in bar.findChildren(QToolButton) if b.text() == "Indsæt")
    minus, plus = zoom_buttons(window)
    assert [group.layout().itemAt(i).widget() for i in range(group.layout().count())] == [minus, window.zoom_box, plus]
    assert bar.layout().indexOf(group) + 1 == bar.layout().indexOf(insert_btn)


def test_buttons_sit_tight_around_box(window):
    minus, plus = zoom_buttons(window)
    box = window.zoom_box
    assert box.x() - (minus.x() + minus.width()) <= 4
    assert plus.x() - (box.x() + box.width()) <= 4


def test_plus_and_minus_step_10(window):
    minus, plus = zoom_buttons(window)
    click(plus)
    click(plus)
    assert window.zoom_box.text() == "120%"
    click(minus)
    assert window.zoom_box.text() == "110%"
    assert round(window.interpreter_view.zoomFactor(), 2) == 1.1


def test_buttons_step_from_typed_zoom(window):
    type_zoom(window, "150")
    click(zoom_buttons(window)[1])
    assert window.zoom_box.text() == "160%"


def test_buttons_stop_at_limits(window):
    minus, plus = zoom_buttons(window)
    type_zoom(window, "30")
    click(minus)
    click(minus)
    assert window.zoom_box.text() == "25%"
    type_zoom(window, "495")
    click(plus)
    click(plus)
    assert window.zoom_box.text() == "500%"


def test_starts_at_100(window):
    assert window.zoom_box.text() == "100%"


def test_ctrl_scroll_shows_zoom(window):
    ctrl_scroll(window, 120)
    ctrl_scroll(window, 120)
    assert window.zoom_box.text() == "120%"


def test_typed_zoom_is_applied(window):
    type_zoom(window, "150")
    assert round(window.interpreter_view.zoomFactor(), 2) == 1.5
    assert window.zoom_box.text() == "150%"


def test_typed_zoom_with_percent_sign(window):
    type_zoom(window, "80%")
    assert round(window.interpreter_view.zoomFactor(), 2) == 0.8
    assert window.zoom_box.text() == "80%"


def test_typed_zoom_is_clamped(window):
    type_zoom(window, "999")
    assert round(window.interpreter_view.zoomFactor(), 2) == 5.0
    assert window.zoom_box.text() == "500%"


def test_each_tab_shows_its_own_zoom(window):
    type_zoom(window, "150")
    window.new_interpreter_tab()
    settle(800)
    assert window.zoom_box.text() == "100%"
    window.switch_tab(-1)
    settle(400)
    assert window.zoom_box.text() == "150%"
