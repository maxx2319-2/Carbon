import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QGraphicsScene
from PySide6.QtGui import QPainterPath, QImage, QPainter, QColor
from PySide6.QtCore import QLineF, QPointF, Qt

app = QApplication(sys.argv)
import gui


def stamtræ_ancestors(person, depth=0):
    found = {person: depth}
    if person.child_of and depth < 3:
        for parent in (person.child_of.father, person.child_of.mother):
            for ancestor, d in stamtræ_ancestors(parent, depth + 1).items():
                found[ancestor] = min(d, found.get(ancestor, d))
    return found


def stamtræ_related(a, b):
    return bool(stamtræ_ancestors(a).keys() & stamtræ_ancestors(b).keys())


def update_path(self):
    line = QLineF(self.father.pos(), self.mother.pos())
    normal = line.normalVector().unitVector()
    path = QPainterPath()
    for offset in ((3, -3) if line.length() and stamtræ_related(self.father, self.mother) else (0,)):
        side = line.translated(QPointF(normal.dx(), normal.dy()) * offset)
        path.moveTo(side.p1())
        path.lineTo(side.p2())
    middle = (self.father.pos() + self.mother.pos()) / 2
    for child in self.children:
        top = child.y() - gui.STAMTRÆ_SIZE / 2
        path.moveTo(middle)
        path.lineTo(middle.x(), top - 14)
        path.lineTo(child.x(), top - 14)
        path.lineTo(child.x(), top)
    self.setPath(path)


gui.CoupleItem.update_path = update_path


def person(kind):
    return gui.PersonItem(kind, lambda: None)


def couple(father, mother, *children):
    c = gui.CoupleItem(father, mother)
    for child in children:
        child.child_of = c
        c.children.append(child)
    return c


def family(levels):
    top_m, top_f = person("M"), person("F")
    root = couple(top_m, top_f)
    return root


cases = []

gm, gf = person("M"), person("F")
son, daughter = person("M"), person("F")
couple(gm, gf, son, daughter)
cases.append(("søskende", son, daughter, True))

other_mother = person("F")
half = person("F")
couple(gm, other_mother, half)
cases.append(("halvsøskende", son, half, True))
cases.append(("far og datter", gm, daughter, True))

aunt_husband = person("M")
niece = person("F")
couple(aunt_husband, daughter, niece)
cases.append(("onkel og niece", son, niece, True))

son_wife = person("F")
cousin_m = person("M")
couple(son, son_wife, cousin_m)
cases.append(("fætter og kusine", cousin_m, niece, True))

stranger = person("F")
cases.append(("ubeslægtede", son, stranger, False))
cases.append(("svoger og svigerinde", aunt_husband, son_wife, False))

cousin_wife, niece_husband = person("F"), person("M")
second_m, second_f = person("M"), person("F")
couple(cousin_m, cousin_wife, second_m)
couple(niece_husband, niece, second_f)
cases.append(("halvfætter og halvkusine (næstsøskendebørn)", second_m, second_f, True))
cases.append(("fætter og halvkusine (1 gen. forskudt)", cousin_m, second_f, True))

second_wife = person("F")
removed = person("F")
couple(second_m, second_wife, removed)
other = person("M")
cases.append(("næstsøskendebarn én gang forskudt", other, removed, False))
removed_m = person("M")
couple(second_m, second_wife, removed_m)
cases.append(("næstsøskendebarn én gang forskudt (rigtig)", removed_m, second_f, False))

bad = 0
for name, a, b, want in cases:
    got = stamtræ_related(a, b)
    bad += got != want
    print(f"{'OK ' if got == want else 'FEJL'} {name}: {got}")
print("fejl:", bad)

scene = QGraphicsScene(0, 0, 400, 300)
for p in (gm, gf):
    scene.addItem(p)
gm.setPos(150, 45); gf.setPos(250, 45)
kids = [son, daughter]
for p in kids:
    scene.addItem(p)
son.setPos(120, 135); daughter.setPos(280, 135)
for c in set(gm.couples + gf.couples):
    if c.scene() is None:
        scene.addItem(c)
    c.update_path()
x = person("M"); y = person("F"); scene.addItem(x); scene.addItem(y); x.setPos(120, 225); y.setPos(220, 225)
c2 = gui.CoupleItem(x, y); scene.addItem(c2)
s1 = gui.CoupleItem(son, daughter); scene.addItem(s1)
image = QImage(800, 600, QImage.Format_ARGB32)
image.fill(QColor(gui.BG))
painter = QPainter(image)
scene.render(painter)
painter.end()
image.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "double_line.png"))
same = person("M"); same2 = person("F"); scene.addItem(same); scene.addItem(same2); same.setPos(300, 225); same2.setPos(300, 225)
print("overlap path ok:", all(v == v for v in (gui.CoupleItem(same, same2).path().boundingRect().width(),)))
