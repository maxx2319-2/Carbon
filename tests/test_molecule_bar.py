import json
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtWidgets import QDialog, QToolButton

from test_stress_window import FakeReply, gui, isolated_settings, settle, window


class PendingReply(FakeReply):
    def __init__(self, body=b"", error=QNetworkReply.NoError):
        super().__init__(body, error)
        self.slots = []
        self.finished = SimpleNamespace(connect=self.slots.append)
        self.aborted = False

    def abort(self):
        self.aborted = True

    def finish(self):
        for slot in self.slots:
            slot()


def name_button(w):
    return [b for b in w.molecule_page.findChildren(QToolButton) if b.text() == "Navn"][0]


@pytest.fixture
def lookup(window, monkeypatch):
    state = SimpleNamespace(posts=[], replies=[], bodies=[], dialog=None)

    def post(request, data):
        state.posts.append(data)
        body, error = state.bodies.pop(0) if state.bodies else (b"", QNetworkReply.NoError)
        state.replies.append(PendingReply(body, error))
        return state.replies[-1]

    monkeypatch.setattr(window.network, "post", post)
    monkeypatch.setattr(gui.NameDialog, "exec", lambda self: (setattr(state, "dialog", self), self.show()))
    window.name_to_structure()
    yield state
    state.dialog.reject()


def test_navn_menu_has_both_lookups(window):
    button = name_button(window)
    assert [a.text() for a in button.menu().actions()] == ["Tegn ud fra navn…", "Find navn"]
    assert button.styleSheet() == gui.tool_style


def test_bar_sits_above_ketcher_edge_to_edge(window):
    window.open_molecule()
    settle(600)
    bar = name_button(window).parentWidget()
    assert bar.mapTo(window.molecule_page, QPoint(0, 0)) == QPoint(0, 0)
    assert bar.width() == window.molecule_page.width()
    assert window.molecule_view.y() == bar.height()


@pytest.fixture
def popups(monkeypatch):
    shown = []
    monkeypatch.setattr(gui.QMessageBox, "exec", lambda self: shown.append(self.text()))
    return shown


def test_found_name_shows_both_names_in_a_popup(window, popups):
    window.show_name(FakeReply(json.dumps({"PropertyTable": {"Properties": [{"Title": "isobutane"}]}}).encode()), "2-methylpropan")
    assert popups == ["IUPAC-navn: 2-methylpropan\nAlmindeligt navn: isobutan"]


def test_common_name_is_translated_to_danish(window, popups):
    window.show_name(FakeReply(json.dumps({"PropertyTable": {"Properties": [{"Title": "Acetic Acid"}]}}).encode()), None)
    assert popups == ["IUPAC-navn: Kan ikke navngives endnu\nAlmindeligt navn: eddikesyre"]


def test_unknown_structure_says_not_found(window, popups):
    window.show_name(FakeReply(b"{}"), None)
    assert popups == ["IUPAC-navn: Kan ikke navngives endnu\nAlmindeligt navn: Ikke fundet"]


def test_find_navn_uses_the_danish_namer(window, popups, monkeypatch):
    replies = []
    monkeypatch.setattr(window.network, "post", lambda request, data: replies.append(PendingReply(b"{}")) or replies[-1])
    window.smiles_to_name("CC(C)C")
    replies[0].finish()
    assert popups == ["IUPAC-navn: 2-methylpropan\nAlmindeligt navn: Ikke fundet"]


def test_find_navn_on_an_empty_canvas_does_nothing(window, popups):
    window.smiles_to_name("")
    assert popups == []


def test_empty_name_does_nothing(lookup):
    lookup.dialog.setTextValue("   ")
    lookup.dialog.accept()
    assert lookup.posts == []
    assert lookup.dialog.isVisible()


def test_dialog_stays_open_while_searching_and_sends_once(lookup):
    lookup.dialog.setTextValue("  acetic acid ")
    lookup.dialog.accept()
    lookup.dialog.accept()
    assert lookup.posts == [b"name=acetic%20acid"]
    assert lookup.dialog.isVisible()
    assert lookup.dialog.labelText() == "Søger…"


def test_not_found_shows_in_the_dialog_and_allows_another_try(lookup):
    lookup.bodies += [(b"", QNetworkReply.NoError), (b"CC(=O)O\n", QNetworkReply.NoError)]
    lookup.dialog.setTextValue("nonsense")
    lookup.dialog.accept()
    lookup.replies[0].finish()
    assert lookup.dialog.isVisible()
    assert "Ikke fundet" in lookup.dialog.labelText()
    lookup.dialog.setTextValue("acetic acid")
    lookup.dialog.accept()
    lookup.replies[1].finish()
    assert not lookup.dialog.isVisible()
    assert lookup.dialog.result() == QDialog.Accepted


def test_found_name_draws_and_closes_the_dialog(window, lookup):
    lookup.bodies.append((b"CC(=O)O\n", QNetworkReply.NoError))
    lookup.dialog.setTextValue("acetic acid")
    lookup.dialog.accept()
    lookup.replies[0].finish()
    assert not lookup.dialog.isVisible()
    assert lookup.dialog.result() == QDialog.Accepted


def test_cancelling_during_a_search_aborts_it(lookup):
    lookup.dialog.setTextValue("acetic acid")
    lookup.dialog.accept()
    lookup.dialog.reject()
    assert lookup.replies[0].aborted
    assert not lookup.dialog.isVisible()


@pytest.mark.xfail(reason="M-07: a lookup without internet says 'Ikke fundet' instead of saying there is no connection", strict=True)
def test_offline_lookup_says_there_is_no_connection(lookup):
    lookup.bodies.append((b"", QNetworkReply.HostNotFoundError))
    lookup.dialog.setTextValue("acetic acid")
    lookup.dialog.accept()
    lookup.replies[0].finish()
    assert "forbindelse" in lookup.dialog.labelText().lower()
