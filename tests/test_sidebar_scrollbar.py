from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from test_context_sidebar import regneark
from test_stress_window import gui, isolated_settings, settle, wait_for, window


def page_right(w):
    view = w.interpreter_stack.currentWidget()
    return view.mapTo(w, QPoint(view.width(), 0)).x()


def test_open_right_sidebar_does_not_cover_the_page(window):
    regneark(window)
    side = window.context_sidebar
    closed = page_right(window)
    assert closed <= side.mapTo(window, QPoint(0, 0)).x()
    QTest.mouseClick(side.handle, Qt.LeftButton)
    assert wait_for(lambda: side.panel.width() == gui.SIDEBAR_WIDTH, 3000)
    settle(100)
    assert page_right(window) <= side.mapTo(window, QPoint(0, 0)).x()
    assert page_right(window) == closed - gui.SIDEBAR_WIDTH
    QTest.mouseClick(side.handle, Qt.LeftButton)
    assert wait_for(lambda: side.panel.width() == 0, 3000)
    settle(100)
    assert page_right(window) == closed
