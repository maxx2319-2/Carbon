import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QLabel
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import Qt, QPointF
from PySide6.QtTest import QTest

app = QApplication(sys.argv)
import gui

body = gui.stamtræ_panel()
body.resize(760, 700)
body.show()
view = body.findChild(gui.StamtræView)
scene = view.scene()


def add(kind, x, gen):
    p = gui.PersonItem(kind, view.changed)
    scene.addItem(p)
    p.setPos(QPointF(x, gui.STAMTRÆ_ROW / 2 + (gen - 1) * gui.STAMTRÆ_ROW))
    view.changed()
    return p


def connect(a, b):
    gui.stamtræ_connect(scene, a, b)
    view.changed()


def couple_of(a, b):
    return next(c for c in a.couples if b in (c.father, c.mother))


def lines(c):
    return sum(1 for i in range(c.path().elementCount()) if c.path().elementAt(i).isMoveTo())


gm, gf = add("M", 300, 1), add("F", 400, 1)
son, daughter = add("M", 250, 2), add("F", 450, 2)
connect(son, daughter)
print("par før forældre (forventet 1 streg):", lines(couple_of(son, daughter)))
connect(gm, gf)
parents = couple_of(gm, gf)
connect(son, parents)
print("efter 1 barn (forventet 1):", lines(couple_of(son, daughter)))
connect(daughter, parents)
print("søskende efter begge børn (forventet 2):", lines(couple_of(son, daughter)))
print("forældre (forventet 1 + 2 børnestreger = 3):", lines(parents))

stranger = add("F", 600, 2)
connect(gm, stranger)
print("bedstefar + fremmed (forventet 1):", lines(couple_of(gm, stranger)))

QApplication.setActiveWindow(body)
view.setFocus()
QTest.qWait(50)
for _ in range(3):
    QTest.keyClick(view, Qt.Key_Z, Qt.ControlModifier)
    QTest.qWait(50)
    print("  efter fortryd: personer", sum(isinstance(i, gui.PersonItem) for i in scene.items()), "par", sum(isinstance(i, gui.CoupleItem) for i in scene.items()))
couples = [i for i in scene.items() if isinstance(i, gui.CoupleItem)]
sib = [c for c in couples if c.father.gen() == 2 and c.mother.gen() == 2]
print("efter 3x fortryd: søskendepar streger (forventet 1, datter er ikke barn længere):", [lines(c) for c in sib])
QTest.keyClick(view, Qt.Key_Y, Qt.ControlModifier)
QTest.qWait(50)
couples = [i for i in scene.items() if isinstance(i, gui.CoupleItem)]
sib = [c for c in couples if c.father.gen() == 2 and c.mother.gen() == 2]
print("efter gentag: søskendepar streger (forventet 2):", [lines(c) for c in sib])

legend = [l.text() for l in body.findChildren(QLabel) if "rask" in l.text()]
print("legend:", legend)
image = QImage(1400, 900, QImage.Format_ARGB32)
image.fill(QColor(gui.BG))
painter = QPainter(image)
scene.render(painter)
painter.end()
image.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "real.png"))
body.grab().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "real_panel.png"))
