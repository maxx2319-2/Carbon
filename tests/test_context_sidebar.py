from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from test_stress_window import gui, isolated_settings, settle, wait_for, window


def regneark(w):
    w.stack.setCurrentIndex(1)
    settle(200)
    return w.stack.widget(1)


def test_regneark_has_left_and_right_sidebar(window):
    page = regneark(window)
    assert set(page.findChildren(gui.Sidebar)) == {window.regneark_sidebar, window.context_sidebar}
    assert window.context_sidebar.isVisible()
    assert window.context_sidebar.geometry().right() > window.interpreter_stack.geometry().center().x()
    assert window.regneark_sidebar.geometry().left() < window.interpreter_stack.geometry().center().x()


def test_right_sidebar_starts_closed_and_toggles(window):
    regneark(window)
    side = window.context_sidebar
    assert side.handle.isChecked()
    assert side.panel.maximumWidth() == 0
    QTest.mouseClick(side.handle, Qt.LeftButton)
    assert wait_for(lambda: side.panel.width() == gui.SIDEBAR_WIDTH, 3000)
    assert side.handle.geometry().right() <= side.panel.geometry().left()
    assert side.geometry().right() >= window.interpreter_stack.geometry().right() - 1
    QTest.mouseClick(side.handle, Qt.LeftButton)
    assert wait_for(lambda: side.panel.width() == 0, 3000)


def test_left_sidebar_keeps_handle_on_its_right(window):
    regneark(window)
    side = window.regneark_sidebar
    QTest.mouseClick(side.handle, Qt.LeftButton)
    assert wait_for(lambda: side.panel.width() == gui.SIDEBAR_WIDTH, 3000)
    assert side.panel.geometry().right() <= side.handle.geometry().left()


def test_tutorial_points_at_the_left_sidebar(window):
    regneark(window)
    steps = window.tutorial.steps
    step = next(s for s in steps if "Indsæt definitioner" in s[2])
    assert step[1]() == [window.regneark_sidebar]
    undo = step[3]()
    assert not window.regneark_sidebar.handle.isChecked()
    assert window.context_sidebar.handle.isChecked()
    undo()
    assert window.regneark_sidebar.handle.isChecked()


def test_tutorial_still_opens_the_kemi_sidebar(window):
    step = next(s for s in window.tutorial.steps if "Vælg et værktøj her" in s[2])
    side = window.kemi_page.findChild(gui.Sidebar)
    assert step[1]() == [side]
    undo = step[3]()
    assert not side.handle.isChecked()
    undo()
    assert side.handle.isChecked()
