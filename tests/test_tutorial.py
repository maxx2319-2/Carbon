import pytest
from PySide6.QtCore import QPoint, QRect, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton, QWidget

from test_stress_window import gui, isolated_settings, settle, wait_for, window


def shown(tour):
    assert wait_for(lambda: not tour.bubble.isHidden(), 5000)


def go_to(tour, index):
    while tour.index < index:
        tour.next_btn.click()
        shown(tour)


def close(w):
    w.tutorial.hide()
    w.close_confirmed = True
    w.close()
    w.deleteLater()
    settle(300)


@pytest.fixture
def new_user(tmp_path, monkeypatch):
    monkeypatch.setattr(gui, "_settings", QSettings(str(tmp_path / "new.ini"), QSettings.IniFormat))
    w = gui.MainWindow()
    w.resize(1400, 900)
    w.show()
    yield w
    close(w)


def test_first_install_asks_about_the_tour_instead_of_showing_news(new_user):
    tour = new_user.tutorial
    shown(tour)
    assert tour.isVisible()
    assert "rundvisning" in tour.text.text()
    assert tour.next_btn.text() == "Start rundvisning"
    assert not tour.back_btn.isVisible()
    assert gui._settings.value("changelog_seen") == gui.version
    settle(500)
    assert not new_user.changelog.isVisible()


@pytest.mark.parametrize("seen", [gui.version, "Bv 0.1"])
def test_existing_users_never_get_the_tour(isolated_settings, monkeypatch, seen):
    isolated_settings.setValue("changelog_seen", seen)
    monkeypatch.setattr(gui.MainWindow, "open_changelog", lambda self, quiet=False: None)
    w = gui.MainWindow()
    w.show()
    settle(300)
    visible = w.tutorial.isVisible()
    close(w)
    assert not visible


def test_skip_closes_the_tour_and_frees_the_keyboard(new_user):
    tour = new_user.tutorial
    shown(tour)
    tour.skip_btn.click()
    assert tour.isHidden()
    assert QWidget.keyboardGrabber() is None


def test_escape_skips_the_tour(new_user):
    tour = new_user.tutorial
    shown(tour)
    go_to(tour, 2)
    QTest.keyClick(tour, Qt.Key_Escape)
    settle(600)
    assert tour.isHidden()
    assert new_user.stack.currentWidget() is new_user.stack.widget(0)


def test_hjaelp_sits_above_afslut_and_starts_the_tour(window):
    buttons = window.drawer.findChildren(QPushButton)
    texts = [b.text() for b in buttons]
    assert texts.index("Hjælp") == texts.index("Afslut") - 1
    window.toggle_drawer()
    settle(400)
    buttons[texts.index("Hjælp")].click()
    shown(window.tutorial)
    assert window.tutorial.index == -1
    assert not window.drawer_open
    window.tutorial.finish()


def test_every_step_highlights_its_widgets_and_cleans_up(window):
    tour = window.tutorial
    start = window.stack.currentWidget()
    sidebars = {page: page.findChild(gui.Sidebar).handle.isChecked() for page in (window.stack.widget(1), window.kemi_page)}
    tour.start()
    shown(tour)
    for i, (page, targets, text, enter) in enumerate(tour.steps):
        go_to(tour, i)
        assert tour.counter.text() == f"{i + 1}/{len(tour.steps)}"
        if page is not None:
            assert window.stack.currentWidget() is page
        for widget in targets():
            assert widget.isVisible()
            assert tour.hole.contains(QRect(widget.mapTo(window, QPoint(0, 0)), widget.size()))
        assert tour.rect().contains(tour.bubble.geometry())
        assert not tour.bubble.geometry().intersects(tour.hole)
        assert tour.arrow is not None
    assert tour.next_btn.text() == "Færdig"
    assert window.drawer_open
    tour.next_btn.click()
    settle(800)
    assert tour.isHidden()
    assert QWidget.keyboardGrabber() is None
    assert window.stack.currentWidget() is start
    assert window.kemi_page.panels["pH"].isHidden()
    assert not window.drawer_open
    for page, collapsed in sidebars.items():
        assert page.findChild(gui.Sidebar).handle.isChecked() == collapsed


def test_back_returns_to_the_previous_page(window):
    tour = window.tutorial
    tour.start()
    shown(tour)
    go_to(tour, 5)
    assert window.stack.currentWidget() is window.kemi_page
    tour.back_btn.click()
    shown(tour)
    assert tour.index == 4
    assert window.stack.currentWidget() is window.stack.widget(1)
    tour.finish()


def test_tour_leaves_an_open_ph_panel_open(window):
    window.open_panel(window.kemi_page, "pH")
    settle(500)
    tour = window.tutorial
    tour.start()
    shown(tour)
    go_to(tour, 8)
    assert not window.kemi_page.panels["pH"].isHidden()
    tour.finish()


def test_tour_follows_a_window_resize(window):
    tour = window.tutorial
    tour.start()
    shown(tour)
    go_to(tour, 11)
    window.resize(900, 700)
    settle(300)
    assert tour.rect() == window.rect()
    assert tour.hole.contains(QRect(window.search.mapTo(window, QPoint(0, 0)), window.search.size()))
    assert tour.rect().contains(tour.bubble.geometry())
    tour.finish()
