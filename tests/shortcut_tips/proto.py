import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QMenu, QToolButton, QWidget, QHBoxLayout, QStyle, QStyleOptionMenuItem, QToolTip
from PySide6.QtGui import QPainter, QColor, QShortcut, QKeySequence, QImage
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest

app = QApplication(sys.argv)
import gui

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
os.makedirs(OUT, exist_ok=True)
SHORTCUT = "#808080"


def shortcut_tip(text, keys):
    return f"{text} <span style='color: {SHORTCUT}'>{keys}</span>"


class ShortcutMenu(QMenu):
    def add(self, text, slot, keys):
        action = self.addAction(text, slot)
        action.setShortcut(keys)
        action.setShortcutContext(Qt.WidgetShortcut)

    def paintEvent(self, event):
        painter = QPainter(self)
        for action in self.actions():
            option = QStyleOptionMenuItem()
            self.initStyleOption(option, action)
            option.rect = self.actionGeometry(action)
            option.text, _, keys = option.text.partition("\t")
            self.style().drawControl(QStyle.CE_MenuItem, option, painter, self)
            painter.setPen(QColor(SHORTCUT))
            painter.drawText(option.rect.adjusted(0, 0, -20, 0), Qt.AlignRight | Qt.AlignVCenter, keys)


page = QWidget()
page.setStyleSheet(f"background-color: {gui.SCROLL};")
row = QHBoxLayout(page)
fired = []

insert_btn = QToolButton()
insert_btn.setText("Indsæt")
insert_btn.setPopupMode(QToolButton.InstantPopup)
insert_menu = ShortcutMenu(insert_btn)
insert_menu.setStyleSheet(gui.menu_style)
insert_menu.add("Sektion", lambda: fired.append("menu Sektion"), "Ctrl+.")
insert_menu.addAction("Billede", lambda: fired.append("menu Billede"))
insert_btn.setMenu(insert_menu)
insert_btn.setStyleSheet(gui.tool_style)
row.addWidget(insert_btn)

file_btn = QToolButton()
file_btn.setText("Fil")
file_btn.setPopupMode(QToolButton.InstantPopup)
file_menu = ShortcutMenu(file_btn)
file_menu.setStyleSheet(f"""
    QMenu {{ background-color: {gui.BUTTON}; color: {gui.TEXT}; border: none; }}
    QMenu::item {{ padding: 6px 20px; }}
    QMenu::item:selected {{ background-color: {gui.HOVER}; }}
""")
file_menu.add("Åbn", lambda: fired.append("menu Åbn"), "Ctrl+O")
file_menu.add("Gem", lambda: fired.append("menu Gem"), "Ctrl+S")
file_menu.add("Gem som", lambda: fired.append("menu Gem som"), "Ctrl+Shift+S")
file_menu.addAction("Eksportér som PDF", lambda: fired.append("menu PDF"))
file_btn.setMenu(file_menu)
file_btn.setStyleSheet(gui.tool_style)
row.addWidget(file_btn)

undo = QToolButton()
undo.setText("U")
undo.setStyleSheet(gui.tool_style)
undo.setToolTip(shortcut_tip("Fortryd", "Ctrl+Z"))
row.addWidget(undo)

QShortcut(QKeySequence.Save, page, lambda: fired.append("QShortcut Gem"), Qt.WidgetWithChildrenShortcut)
QShortcut(QKeySequence("Ctrl+."), page, lambda: fired.append("QShortcut Sektion"), Qt.WidgetWithChildrenShortcut)
page.resize(400, 60)
page.show()
QApplication.setActiveWindow(page)
undo.setFocus()
QTest.qWait(100)

QTest.keyClick(undo, Qt.Key_S, Qt.ControlModifier)
QTest.keyClick(undo, Qt.Key_Period, Qt.ControlModifier)
QTest.qWait(100)
print("shortcuts with menus closed:", fired)

print("action texts:", [a.text() for a in insert_menu.actions()], [a.text() for a in file_menu.actions()])

for name, menu in (("insert", insert_menu), ("file", file_menu)):
    menu.popup(QPoint(0, 0))
    QTest.qWait(100)
    menu.setActiveAction(menu.actions()[1])
    QTest.qWait(100)
    shot = menu.grab()
    shot.scaled(shot.width() * 2, shot.height() * 2).save(os.path.join(OUT, f"menu_{name}.png"))
    menu.hide()

QToolTip.showText(undo.mapToGlobal(QPoint(0, 0)), undo.toolTip(), undo)
QTest.qWait(200)
tips = [w for w in QApplication.topLevelWidgets() if w.metaObject().className() == "QTipLabel" and w.isVisible()]
if tips:
    shot = tips[0].grab()
    shot.scaled(shot.width() * 3, shot.height() * 3).save(os.path.join(OUT, "tooltip.png"))
print("tooltip found:", bool(tips))
