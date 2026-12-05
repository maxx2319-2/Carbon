import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))

from PySide6.QtCore import Qt, QPoint, QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QToolButton, QApplication, QToolTip

from test_stress_window import gui, js, ready, settle

OUT = os.path.join(HERE, "shots")
os.makedirs(OUT, exist_ok=True)
settings_file = os.path.join(OUT, "carbon.ini")
if os.path.exists(settings_file):
    os.remove(settings_file)
gui._settings = QSettings(settings_file, QSettings.IniFormat)
gui._settings.setValue("changelog_seen", gui.version)
saved = []
gui.MainWindow.save_regneark = lambda self: saved.append("save")

w = gui.MainWindow()
w.resize(1400, 900)
w.show()
ready(w.interpreter_view)
w.open_interpreter()
settle(400)


def press(key, modifiers=Qt.ControlModifier):
    w.focus_interpreter()
    settle(200)
    QTest.keyClick(w.interpreter_view.focusProxy(), key, modifiers)
    settle(400)


press(Qt.Key_S)
print("Ctrl+S saves:", saved == ["save"])
before = json.loads(js(w.interpreter_view, "JSON.stringify(lines().map(modeOf))"))
press(Qt.Key_Period)
after = json.loads(js(w.interpreter_view, "JSON.stringify(lines().map(modeOf))"))
print("Ctrl+. adds section:", "section" in after and "section" not in before)

page = w.stack.widget(1)
for button in [w.undo_btn, w.redo_btn, w.bold_btn, w.italic_btn, *w.line_type.buttons.values()] + [b for b in page.findChildren(QToolButton) if b.text() == "+"]:
    print("tooltip:", button.toolTip())

for name in ("Indsæt", "Fil"):
    btn = next(b for b in page.findChildren(QToolButton) if b.text() == name)
    menu = btn.menu()
    print(name, type(menu).__name__, [(a.text(), a.shortcut().toString()) for a in menu.actions()])
    menu.popup(QPoint(0, 0))
    settle(200)
    menu.setActiveAction(menu.actions()[0])
    settle(100)
    shot = menu.grab()
    shot.save(os.path.join(OUT, f"real_{name}.png"))
    menu.hide()

QToolTip.showText(w.bold_btn.mapToGlobal(QPoint(0, 0)), w.bold_btn.toolTip(), w.bold_btn)
settle(300)
tips = [t for t in QApplication.topLevelWidgets() if t.metaObject().className() == "QTipLabel" and t.isVisible()]
if tips:
    tips[0].grab().save(os.path.join(OUT, "real_tooltip.png"))
print("tooltip shown:", bool(tips))
w.ask_close = lambda title, text: True
w.close()
settle(300)
